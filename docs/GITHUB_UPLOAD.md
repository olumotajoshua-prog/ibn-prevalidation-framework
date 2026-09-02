# Put the Repository on GitHub

## Command-line method

1. Sign in to GitHub and create a new empty repository named `ibn-prevalidation-framework`.
2. Keep it Public if your department requires an examiner-accessible URL; otherwise confirm the required visibility with your supervisor.
3. Do not ask GitHub to add a README, `.gitignore`, or license because they already exist here.
4. In the extracted project folder, run:

```bash
git init
git add .
git commit -m "Complete IBN pre-validation framework"
git branch -M main
git remote add origin https://github.com/olumotajoshua-prog/ibn-prevalidation-framework.git
git push -u origin main
```

5. Open the repository page and confirm the README renders.
6. Open **Actions** and confirm `Test IBN Framework` finishes with a green check.

## GitHub web-upload method

If Git is not configured on the Ubuntu VM:

1. Extract the ZIP file on your computer.
2. Create the empty GitHub repository.
3. Select **Add file -> Upload files**.
4. Drag the contents of `ibn-prevalidation-framework` into the upload area. Upload the contents, not the outer folder itself.
5. Use the commit message `Complete IBN pre-validation framework` and commit to `main`.

The command-line method is preferred because it preserves executable permissions and is easier to update.

## Final submission checks

- The repository opens without requiring access to your VM.
- `README.md` is visible on the front page.
- `config`, `controller`, `data`, `docs`, `examples`, `experiments`, `scenarios`, `scripts`, `src`, `tests`, and `topology` are present.
- The Actions workflow is green.
- No `.venv`, VM image, password, token, or private packet capture is present.
- The repository URL has been copied into the required submission form or appendix.

## Update the repository after a change

```bash
git status
git add .
git commit -m "Describe the correction"
git push
```
