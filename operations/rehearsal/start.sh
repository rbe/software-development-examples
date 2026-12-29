# The part of the provider: puts your key into the new server and starts SSH.
install -m 600 /key.pub /root/.ssh/authorized_keys
ssh-keygen -A
# After a restart: there is no systemd here that would do what prepare.sh has set up.
if id aimee > /dev/null 2>&1; then
	sysctl --quiet --load /etc/sysctl.d/80-aimee.conf
	su - aimee -c "podman start --all"
fi
exec /usr/sbin/sshd -D -e
