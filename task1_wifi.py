#!/usr/bin/env python3
"""
7COM2008 Wireless, Mobile and Cloud Networking - TASK 1
Student ID : 25095425
Assigned UDP port : 5628

Wi-Fi network with 2 access points (D-Link DI524 model, WPA2, failMode
standalone) joined by a wired link (linear topology) and 2 stations on a
Class C private network (192.168.10.0/24).

STA1 starts inside AP1's coverage and, between t=10 s and t=20 s, walks
40 m into AP2's coverage (40 m / 10 s = 4 m/s, inside min_v=1 .. max_v=5).
The UDP station stays still next to AP2.

Run:   sudo python3 task1_wifi.py
"""

from mininet.log import setLogLevel, info
from mn_wifi.net import Mininet_wifi
from mn_wifi.node import OVSKernelAP
from mn_wifi.cli import CLI

STUDENT_ID = '25095425'          # used as the WPA2 password on every node


def topology():
    # ac_method='ssf' = "strongest signal first": lets STA1 hand over
    # from AP1 to AP2 while it moves.
    net = Mininet_wifi(accessPoint=OVSKernelAP, ac_method='ssf')

    info('*** Creating access points (DI524, WPA2, standalone)\n')
    ap1 = net.addAccessPoint('ap1', mac='00:00:00:00:01:01',
                             ssid='UH-AP1', mode='g', channel='1',
                             model='DI524', range=35,
                             position='20,60,0',
                             encrypt='wpa2', passwd=STUDENT_ID,
                             failMode='standalone')
    ap2 = net.addAccessPoint('ap2', mac='00:00:00:00:01:02',
                             ssid='UH-AP2', mode='g', channel='6',
                             model='DI524', range=35,
                             position='80,60,0',
                             encrypt='wpa2', passwd=STUDENT_ID,
                             failMode='standalone')

    info('*** Creating stations (Class C private addresses)\n')
    sta1 = net.addStation('sta1', mac='00:00:00:00:00:11',
                          ip='192.168.10.1/24', range=20,
                          position='20,45,0',
                          encrypt='wpa2', passwd=STUDENT_ID,
                          min_v=1, max_v=5)
    udp = net.addStation('udp', mac='00:00:00:00:00:12',
                         ip='192.168.10.2/24', range=20,
                         position='85,40,0',
                         encrypt='wpa2', passwd=STUDENT_ID)

    info('*** Configuring wifi nodes\n')
    net.configureNodes()

    info('*** Creating the wired link AP1 <-> AP2 (linear topology)\n')
    net.addLink(ap1, ap2)

    # Mininet-WiFi GUI (the graph window used for the screenshots)
    net.plotGraph(max_x=110, max_y=100)

    info('*** Configuring mobility for STA1 (10 s -> 20 s)\n')
    net.startMobility(time=0, mob_rep=1, reverse=False)
    net.mobility(sta1, 'start', time=10, position='20,45,0')   # in AP1 cell
    net.mobility(sta1, 'stop', time=20, position='60,45,0')    # in AP2 cell
    net.stopMobility(time=21)

    info('*** Starting network\n')
    net.build()
    ap1.start([])      # no controller: failMode=standalone -> APs act as
    ap2.start([])      # normal learning switches

    info('\n*** Useful commands:\n'
         '    sta1 iw dev sta1-wlan0 link        (which AP is STA1 on?)\n'
         '    sta1 ping -c 5 192.168.10.2        (STA1 -> UDP)\n'
         '    udp iperf -s -u -p 5628 -i 1        (UDP server)\n'
         '    sta1 iperf -c 192.168.10.2 -u -p 5628 -b 10M -t 120 -i 1\n\n')

    CLI(net)

    info('*** Stopping network\n')
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology()
