"""Ryu OpenFlow 1.3 learning-switch controller for the IBN test bed."""

from __future__ import annotations

# Ryu 4.34 imports a constant removed by newer Eventlet releases. Defining the
# sentinel before importing Ryu keeps the thesis version usable on Ubuntu 22.04.
import eventlet.wsgi

if not hasattr(eventlet.wsgi, "ALREADY_HANDLED"):
    eventlet.wsgi.ALREADY_HANDLED = object()

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.lib.packet import ethernet, ether_types, packet
from ryu.ofproto import ofproto_v1_3


class IntentController(app_manager.RyuApp):
    """Connect Open vSwitch to the pre-validation demonstration network."""

    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mac_to_port: dict[int, dict[str, int]] = {}
        self.logger.info("=== Intent-Based SDN Controller Started ===")

    @staticmethod
    def add_flow(datapath, priority, match, actions, buffer_id=None):
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto
        instructions = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        arguments = {
            "datapath": datapath,
            "priority": priority,
            "match": match,
            "instructions": instructions,
        }
        if buffer_id is not None:
            arguments["buffer_id"] = buffer_id
        datapath.send_msg(parser.OFPFlowMod(**arguments))

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, event):
        datapath = event.msg.datapath
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)
        self.logger.info("Switch connected: %016x", datapath.id)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, event):
        message = event.msg
        datapath = message.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = message.match["in_port"]
        parsed = packet.Packet(message.data)
        frame = parsed.get_protocol(ethernet.ethernet)
        if frame is None or frame.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        datapath_id = datapath.id
        self.mac_to_port.setdefault(datapath_id, {})
        self.mac_to_port[datapath_id][frame.src] = in_port
        out_port = self.mac_to_port[datapath_id].get(frame.dst, ofproto.OFPP_FLOOD)
        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=frame.dst)
            if message.buffer_id != ofproto.OFP_NO_BUFFER:
                self.add_flow(datapath, 1, match, actions, message.buffer_id)
                return
            self.add_flow(datapath, 1, match, actions)

        data = None if message.buffer_id != ofproto.OFP_NO_BUFFER else message.data
        datapath.send_msg(
            parser.OFPPacketOut(
                datapath=datapath,
                buffer_id=message.buffer_id,
                in_port=in_port,
                actions=actions,
                data=data,
            )
        )

