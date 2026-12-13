# Run the V5 live desk on this Windows PC (until the server is ready). Keep the window open during market hours.
# Use a separate clone of the repository for the desk, not your working copy: the desk runs "git pull" every morning.
# Settings: $HOME\.v5_live_desk.env (copy deploy\live_desk.env.example and fill it in).
$env:PYTHONUTF8 = "1"
Set-Location (Split-Path $PSScriptRoot -Parent)
python -m live_desk.run --env-file "$HOME\.v5_live_desk.env"
