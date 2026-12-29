#!/bin/sh
# Prepares a new server with Ubuntu or Debian, once, as root: Podman, and an account aimee that is not an administrator.
set -eu
command -v podman-compose > /dev/null || { apt-get update; apt-get install -y podman podman-compose; }
id aimee > /dev/null 2>&1 || useradd --create-home --shell /bin/bash aimee

# The key that opens root also opens aimee. Passwords open nothing.
install -d -m 700 -o aimee -g aimee /home/aimee/.ssh
install -m 600 -o aimee -g aimee /root/.ssh/authorized_keys /home/aimee/.ssh/authorized_keys
echo "PasswordAuthentication no" > /etc/ssh/sshd_config.d/10-aimee.conf

# aimee may open the ports from 80 on. Its containers start again after a restart of the server.
echo "net.ipv4.ip_unprivileged_port_start = 80" > /etc/sysctl.d/80-aimee.conf
sysctl --quiet --load /etc/sysctl.d/80-aimee.conf
if [ -d /run/systemd/system ]; then
	systemctl reload ssh
	loginctl enable-linger aimee
	systemctl --user --machine aimee@ enable podman-restart.service
else # the server of the rehearsal has no systemd
	kill -HUP "$(cat /run/sshd.pid)"
fi
echo "ready"
