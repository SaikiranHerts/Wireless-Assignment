#!/usr/bin/env python3
"""
7COM2008 Wireless, Mobile and Cloud Networking - TASK 2
Student ID : 25095425
Assigned TCP pair : client H3 (Lecture Room C) -> Server 1, port 1172

University of Hertfordshire campus: old building (Lecture Rooms A-D),
new building (Lecture Rooms E-F) and the Server Room, joined in a RING
of OpenFlow 1.3 switches managed by an ONOS remote controller.

    s1(A) - s2(B) - s3(C) - s4(D) - s7(Server Room) - s6(F) - s5(E) - s1(A)

All hosts use Class B private addresses in 172.16.0.0/16.

Run (ONOS must already be running, apps openflow + fwd active):
    sudo python3 task2_onos.py                 # ONOS on this machine
    sudo python3 task2_onos.py 192.168.56.101  # ONOS on another IP
"""

import sys
import json
import base64
import urllib.request

from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.link import TCLink
from mininet.cli import CLI
from mininet.log import setLogLevel, info

ONOS_IP = sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1'

# name, IP (Class B /16), MAC, room, access switch
HOSTS = [
    ('h1',      '172.16.1.1/16',   '00:00:00:00:00:01', 'Lecture Room A', 's1'),
    ('h2',      '172.16.2.1/16',   '00:00:00:00:00:02', 'Lecture Room B', 's2'),
    ('h3',      '172.16.3.1/16',   '00:00:00:00:00:03', 'Lecture Room C', 's3'),
    ('h4',      '172.16.4.1/16',   '00:00:00:00:00:04', 'Lecture Room D', 's4'),
    ('h5',      '172.16.5.1/16',   '00:00:00:00:00:05', 'Lecture Room E', 's5'),
    ('h6',      '172.16.6.1/16',   '00:00:00:00:00:06', 'Lecture Room F', 's6'),
    ('server1', '172.16.100.1/16', '00:00:00:00:01:01', 'Server Room',    's7'),
    ('server2', '172.16.100.2/16', '00:00:00:00:01:02', 'Server Room',    's7'),
]

SWITCHES = [
    ('s1', 'Room A switch'), ('s2', 'Room B switch'),
    ('s3', 'Room C switch'), ('s4', 'Room D switch'),
    ('s5', 'Room E switch'), ('s6', 'Room F switch'),
    ('s7', 'Server Room switch'),
]

# The ring: old building -> server room -> new building -> back to old
RING = [('s1', 's2'), ('s2', 's3'), ('s3', 's4'), ('s4', 's7'),
        ('s7', 's6'), ('s6', 's5'), ('s5', 's1')]


def push_names_to_onos():
    """Optional: label switches/hosts in the ONOS GUI via the REST API."""
    cfg = {'devices': {}, 'hosts': {}}
    for i, (sw, label) in enumerate(SWITCHES, start=1):
        cfg['devices']['of:%016x' % i] = {'basic': {'name': label}}
    for name, ip, mac, room, _ in HOSTS:
        cfg['hosts']['%s/None' % mac.upper()] = {
            'basic': {'name': '%s (%s)' % (name.upper(), room)}}
    req = urllib.request.Request(
        'http://%s:8181/onos/v1/network/configuration' % ONOS_IP,
        data=json.dumps(cfg).encode(), method='POST',
        headers={'Content-Type': 'application/json',
                 'Authorization': 'Basic ' +
                 base64.b64encode(b'onos:rocks').decode()})
    try:
        urllib.request.urlopen(req, timeout=5)
        info('*** Device / host names pushed to ONOS GUI\n')
    except Exception as err:          # GUI labels are a nice-to-have only
        info('*** (Could not push names to ONOS: %s)\n' % err)


def topology():
    net = Mininet(controller=None, switch=OVSSwitch, link=TCLink,
                  autoSetMacs=False)

    info('*** Adding ONOS remote controller at %s:6653\n' % ONOS_IP)
    net.addController('c0', controller=RemoteController,
                      ip=ONOS_IP, port=6653)

    info('*** Adding one switch per room (OpenFlow 1.3)\n')
    sw = {}
    for i, (name, _) in enumerate(SWITCHES, start=1):
        sw[name] = net.addSwitch(name, dpid='%016x' % i,
                                 protocols='OpenFlow13')

    info('*** Adding PCs and servers\n')
    for name, ip, mac, room, access in HOSTS:
        host = net.addHost(name, ip=ip, mac=mac)
        net.addLink(host, sw[access], bw=100)      # 100 Mbps access links

    info('*** Building the ring between rooms\n')
    for a, b in RING:
        net.addLink(sw[a], sw[b], bw=100)          # 100 Mbps backbone

    net.start()
    push_names_to_onos()

    info('\n*** Wait ~10 s for ONOS to discover links, then run: pingall\n'
         '*** TCP test (assigned pair H3 -> Server 1, port 1172):\n'
         '    server1 iperf -s -p 1172 -i 1 &        (or in xterm server1)\n'
         '    h3 iperf -c 172.16.100.1 -p 1172 -t 120 -i 1\n\n')
    CLI(net)
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology()
