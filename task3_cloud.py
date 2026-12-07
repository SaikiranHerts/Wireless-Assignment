#!/usr/bin/env python3
"""
7COM2008 Wireless, Mobile and Cloud Networking - TASK 3
Student ID : 25095425

Cloud-service emulation: H1 and H2 sit on switch s1; s1-s2-s3 form a
chain; s3 connects to a NAT node that gives the emulated network access
to the Internet, where the static website is hosted on render.com.

    H1 \
        s1 ---- s2 ---- s3 ---- nat0 ---- Internet (render.com)
    H2 /

Run:   sudo python3 task3_cloud.py
Then:  xterm h1   ->   curl -I https://<your-site>.onrender.com
                       lynx https://<your-site>.onrender.com
"""

import os
import shutil

from mininet.net import Mininet
from mininet.node import OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel, info

RESOLV = '/etc/resolv.conf'
RESOLV_BACKUP = '/tmp/resolv.conf.mininet-backup'


def fix_dns():
    """Mininet hosts cannot reach Ubuntu's local DNS stub (127.0.0.53)
    because they live in their own network namespace, so point DNS at a
    public resolver while the emulation runs (restored on exit)."""
    try:
        with open(RESOLV) as f:
            content = f.read()
    except OSError:
        return False
    if '127.0.0.53' not in content:
        return False
    shutil.copy(RESOLV, RESOLV_BACKUP)
    with open(RESOLV, 'w') as f:
        f.write('nameserver 8.8.8.8\nnameserver 1.1.1.1\n')
    info('*** DNS temporarily set to 8.8.8.8 / 1.1.1.1\n')
    return True


def restore_dns(changed):
    if changed and os.path.exists(RESOLV_BACKUP):
        shutil.copy(RESOLV_BACKUP, RESOLV)
        info('*** Original DNS settings restored\n')


def topology():
    # 192.168.50.0/24 avoids clashing with VirtualBox's 10.0.2.0/24 NAT.
    net = Mininet(controller=None, switch=OVSKernelSwitch,
                  ipBase='192.168.50.0/24')

    info('*** Adding 3 switches (standalone learning switches)\n')
    s1 = net.addSwitch('s1', failMode='standalone')
    s2 = net.addSwitch('s2', failMode='standalone')
    s3 = net.addSwitch('s3', failMode='standalone')

    info('*** Adding 2 hosts\n')
    h1 = net.addHost('h1', ip='192.168.50.1/24', mac='00:00:00:00:00:01')
    h2 = net.addHost('h2', ip='192.168.50.2/24', mac='00:00:00:00:00:02')

    info('*** Creating links (Figure 3)\n')
    net.addLink(h1, s1)
    net.addLink(h2, s1)
    net.addLink(s1, s2)
    net.addLink(s2, s3)

    info('*** Adding NAT on s3 -> Internet (sets default route on hosts)\n')
    net.addNAT(name='nat0', connect=s3, ip='192.168.50.254/24').configDefault()

    net.start()
    dns_changed = fix_dns()

    info('\n*** Try:  h1 ping -c 3 8.8.8.8\n'
         '***       h1 curl -I https://<your-site>.onrender.com\n'
         '***       xterm h1   then   lynx https://<your-site>.onrender.com\n\n')
    try:
        CLI(net)
    finally:
        restore_dns(dns_changed)
        net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology()
