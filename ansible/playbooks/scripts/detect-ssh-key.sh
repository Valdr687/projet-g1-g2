#!/usr/bin/env bash
# Detect the first available SSH agent socket with loaded keys.
# Candidate sockets in priority order:
#   1. 1Password agent
#   2. Current SSH_AUTH_SOCK (may be set by the user's shell or desktop)
#   3. GNOME Keyring
#   4. macOS launchd SSH agent
set -euo pipefail

candidates=(
  "$HOME/.1password/agent.sock"
  "${SSH_AUTH_SOCK:-}"
  "/run/user/$(id -u)/gcr/ssh"
  "/run/user/$(id -u)/keyring/ssh"
)

# macOS: expand glob for launchd sockets
if [ -n "${TMPDIR:-}" ]; then
  for f in "$TMPDIR"/com.apple.launchd.*/Listeners; do
    [ -S "$f" ] && candidates+=("$f")
  done
fi

for sock in "${candidates[@]}"; do
  [ -n "$sock" ] || continue
  [ -S "$sock" ] || continue
  keys=$(SSH_AUTH_SOCK="$sock" ssh-add -L 2>/dev/null) || continue
  if [ -n "$keys" ]; then
    echo "$keys"
    exit 0
  fi
done

echo "ERROR: No SSH keys found in any agent socket." >&2
echo "Make sure your SSH agent (e.g. 1Password) is running and has keys loaded." >&2
echo "You can check with: ssh-add -L" >&2
exit 1
