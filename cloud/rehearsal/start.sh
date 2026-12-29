# The part of the provider: puts your key into the new server and starts SSH.
install -m 600 /key.pub /root/.ssh/authorized_keys
ssh-keygen -A
exec /usr/sbin/sshd -D -e
