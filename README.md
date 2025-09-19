# First Hop Redundancy Protocols (FHRP) – HSRP, VRRP, GLBP

This repository explains **First Hop Redundancy Protocols (FHRP)** including **HSRP, VRRP, and GLBP**, and 
demonstrates a hands-on lab for configuring HSRP in a Cisco networking environment.  

---

## 📑 Navigation

1. [Overview](#overview)  
2. [Hot Standby Router Protocol (HSRP)](#hot-standby-router-protocol-hsrp)  
   - [Operation](#operation)  
   - [Version 2](#version-2)  
3. [Virtual Router Redundancy Protocol (VRRP)](#virtual-router-redundancy-protocol-vrrp)  
   - [Implementation](#implementation)  
   - [Elections](#elections-of-primaryactive-routers)  
4. [Gateway Load Balancing Protocol (GLBP)](#gateway-load-balancing-protocol-glbp)  
5. [Lab – HSRP Configuration](#lab--hsrp-configuration)  
   - [Topology](#topology)  
   - [Script](#script-to-run-all-configs)
   - [Router Configuration](#router-configuration)  
   - [End-Host Configuration](#end-host-configuration)  
   - [Verifying Interfaces](#verifying-interfaces)  
   - [HSRP Setup](#hsrp-setup)  
   - [Review the configuration](#review-the-configuration)
   - [OSPFv2 Setup](#ospfv2-setup)  
   - [Testing and Failover](#testing-and-failover)  
6. [Conclusion](#conclusion)

---

## Overview

First Hop Redundancy Protocols (FHRP) provide fault tolerance for the **default gateway** in a subnet. 
If the primary router fails, a standby router automatically takes over, ensuring uninterrupted connectivity for end-hosts.  

---

## Hot Standby Router Protocol (HSRP)

HSRP is a Cisco proprietary redundancy protocol.  
- Defined in **RFC 2281 (Version 1)** for IPv4.  
- **Version 2** adds IPv6 support and scalability improvements (up to 4096 groups).  

### Operation
- The router with the highest **priority** becomes the **active gateway**.  
- Uses a **virtual IP** and **virtual MAC** for seamless failover.  
- If the active router fails, the standby router takes over without requiring host reconfiguration.  

| HSRP Version | IP Protocol | Group Address | UDP Port | Virtual MAC Address |
|--------------|-------------|---------------|----------|----------------------|
| 1            | IPv4        | 224.0.0.2     | 1985     | 00:00:0c:07:ac:XX   |
| 2 (IPv4)     | IPv4        | 224.0.0.102   | 1985     | 00:00:0c:9f:fX:XX   |
| 2 (IPv6)     | IPv6        | ff02::66      | 2029     | 00:05:73:a0:0X:XX   |

---

## Virtual Router Redundancy Protocol (VRRP)

An open standard protocol that provides automatic router assignment to increase reliability.  

### Implementation
- Virtual MAC: `00-00-5E-00-01-XX`  
- Multicast communication:  
  - IPv4: `224.0.0.18`, Protocol 112  
  - IPv6: `ff02::12`, Protocol 112  

### Elections of Primary/Active Routers
- Highest **priority** wins (default 100, max 255).  
- If equal priority → highest **IP address** wins.  
- Failover occurs if primary fails (misses 3x advertisement timer).  

---

## Gateway Load Balancing Protocol (GLBP)

A Cisco proprietary protocol that provides **load balancing** in addition to redundancy.  

- Elects one **AVG (Active Virtual Gateway)**.  
- Other routers become **AVFs (Active Virtual Forwarders)**.  
- ARP responses are distributed across multiple routers → load sharing.  
- Default load balancing: **round-robin**.  
- Multicast: `224.0.0.102` (UDP 3222).  

---

## Lab – HSRP Configuration

This lab demonstrates configuring **HSRP** on a subnet with R2 (standby) and R3 (active).  

### Topology
- **Virtual IP**: `10.0.1.254`  
- **Active Router**: R3  
- **Standby Router**: R2  

![HSRP Topology](ccna-hsrp-1.png)

---

### Script to run all configs

```shell
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Verify port configuration matches your GNS3 setup
python3 script.py
```

### Router Configuration

We will start with configuring all routers interfaces

#### R1
```bash
# Configuring R1's G0/0 interface leading to virbr0 network to access internet
R1#conf t
Enter configuration commands, one per line.  End with CNTL/Z.
R1(config)#int g0/0
R1(config-if)#ip address 192.168.122.250 255.255.255.0
R1(config-if)#no shutdown 
*Sep  3 08:44:48.743: %LINK-3-UPDOWN: Interface GigabitEthernet0/0, changed state to up
*Sep  3 08:44:49.743: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to up
```

```bash
R1(config-if)#int g2/0
R1(config-if)#ip address 203.0.113.6 255.255.255.252
R1(config-if)#no shutdown 
*Sep  3 08:46:35.907: %LINK-3-UPDOWN: Interface GigabitEthernet2/0, changed state to up
*Sep  3 08:46:36.907: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet2/0, changed state to up
```

```bash
R1(config-if)#int g3/0
R1(config-if)#ip address 203.0.113.2 255.255.255.252
R1(config-if)#no shutdown 
*Sep  3 08:48:35.239: %LINK-3-UPDOWN: Interface GigabitEthernet3/0, changed state to up
*Sep  3 08:48:36.239: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet3/0, changed state to up
```


#### R2
```bash
R2(config)#int g0/0
R2(config-if)#ip address 203.0.113.5 255.255.255.252
R2(config-if)#no shutdown 
*Sep  3 08:48:32.527: %LINK-3-UPDOWN: Interface GigabitEthernet0/0, changed state to up
*Sep  3 08:48:33.527: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to up
```

```bash
R2(config-if)#int g2/0
R2(config-if)#ip address 10.0.1.252 255.255.255.0
R2(config-if)#no shutdown 
*Sep  3 08:49:21.291: %LINK-3-UPDOWN: Interface GigabitEthernet2/0, changed state to up
*Sep  3 08:49:22.291: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet2/0, changed state to up
```

#### R3
Repeat the same commands for R3 with IP addresses as topology shows


### End-Host Configuration
Configuring end-hosts with their own IP addresses and setting virtual IP as default gateway 

#### PC1

```bash
root@PC1:~# ip addr add 10.0.1.1/24 dev eth0
root@PC1:~# ip route add default via 10.0.1.254
```

#### PC2

```bash
root@PC2:~# ip addr add 10.0.1.2/24 dev eth0
root@PC2:~# ip route add default via 10.0.1.254

```

## Verifying Interfaces

#### R1
```bash
R1#show ip int br
Interface                  IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0         192.168.122.250 YES manual up                    up      
GigabitEthernet2/0         203.0.113.6     YES manual up                    up      
GigabitEthernet3/0         203.0.113.2     YES manual up                    up      
```

#### R2

```bash
R2#show ip int br
Interface                  IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0         203.0.113.5     YES manual up                    up      
GigabitEthernet2/0         10.0.1.252      YES manual up                    up      
```

#### R3

```bash
R3#show ip int br
Interface                  IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0         203.0.113.1     YES NVRAM  up                    up      
GigabitEthernet2/0         10.0.1.253      YES NVRAM  up                    up      
```


## HSRP Setup

#### R2

```bash
R2(config-if)#int g2/0
R2(config-if)#standby version 2
R2(config-if)#standby 1 priority 50  
R2(config-if)#standby 1 preempt 
R2(config-if)#standby 1 ip 10.0.1.254
```
#### R3

```bash
R3(config-if)#int g2/0
R3(config-if)#standby version 2
R3(config-if)#standby 1 priority 200  
R3(config-if)#standby 1 preempt 
R3(config-if)#standby 1 ip 10.0.1.254
```

## Review the configuration

#### R2

```bash
R2#show standby 
GigabitEthernet2/0 - Group 1 (version 2)
  State is Standby
    4 state changes, last state change 00:00:25
  Virtual IP address is 10.0.1.254
  Active virtual MAC address is 0000.0c9f.f001
    Local virtual MAC address is 0000.0c9f.f001 (v2 default)
  Hello time 3 sec, hold time 10 sec
    Next hello sent in 1.760 secs
  Preemption enabled
  Active router is 10.0.1.253, priority 200 (expires in 10.304 sec)
    MAC address is ca03.cda8.0038
  Standby router is local
  Priority 50 (configured 50)
  Group name is "hsrp-Gi2/0-1" (default)
```

#### R3

```bash
R3#show standby 
GigabitEthernet2/0 - Group 1 (version 2)
  State is Active
    1 state change, last state change 00:00:07
  Virtual IP address is 10.0.1.254
  Active virtual MAC address is 0000.0c9f.f001
    Local virtual MAC address is 0000.0c9f.f001 (v2 default)
  Hello time 3 sec, hold time 10 sec
    Next hello sent in 1.008 secs
  Preemption enabled
  Active router is local
  Standby router is unknown
  Priority 200 (configured 200)
  Group name is "hsrp-Gi2/0-1" (default)
```

Verification (show standby) confirms:
- R2 is Standby
- R3 is Active

## OSPFv2 Setup
To automate routing and avoid static routes, OSPFv2 will be enabled

#### R2
```bash
R2(config)#router ospf 1 
R2(config-router)#passive-interface g2/0
R2(config-router)#network 10.0.1.0 0.0.0.255 area 0
R2(config-router)#network 203.0.113.4 0.0.0.3 area 0
```

#### R3
```bash
R3(config)#router ospf 1
R3(config-router)#passive-interface g2/0
R3(config-router)#network 10.0.1.0 0.0.0.255 area 0
R3(config-router)#network 203.0.113.0 0.0.0.3 area 0
```

#### R1
```bash
# Setting default gateway
R1(config)#ip route 0.0.0.0 0.0.0.0 192.168.122.1 

R1(config)#router ospf 1
R1(config-router)#passive-interface g0/0
R1(config-router)#network 203.0.113.4 0.0.0.3 area 0
R1(config-router)#network 203.0.113.0 0.0.0.3 area 0
*Sep  3 16:31:57.522: %OSPF-5-ADJCHG: Process 1, Nbr 203.0.113.5 on GigabitEthernet2/0 from LOADING to FULL, Loading Done
*Sep  3 16:32:05.646: %OSPF-5-ADJCHG: Process 1, Nbr 203.0.113.1 on GigabitEthernet3/0 from LOADING to FULL, Loading Done
R1(config-router)#network 192.168.122.0 0.0.0.255 area 0
R1(config-router)#default-information originate 
```


## Testing and Failover

In this section we will traceroute some resources to see
what routers are used and what would happen if R3 fails (R3 is active now)

#### Traceroute to R1 in virbr0 network
```bash
root@PC1:~# traceroute 192.168.122.250
traceroute to 192.168.122.250 (192.168.122.250), 30 hops max, 60 byte packets
 1  10.0.1.253 (10.0.1.253)  9.588 ms  9.562 ms  9.545 ms
 2  203.0.113.2 (203.0.113.2)  25.554 ms  25.540 ms  25.519 ms
```

As we can see, the traffic passes through 10.0.1.253 which is R3

#### R3 Failover

To verify FHRP set-up we will shutdown R3 so that R2 will become active router
and monitor gratuitous ARP reply from R2 to force switches to refresh MAC tables.

To catch gratuitous ARP we will monitor link between DSW1 and DSW2 using Wireshark with ARP filter.

![ccna-hsrp-2.png](ccna-hsrp-2.png)

As we can see, R2 advertises its readiness to take R3's role and forces switches to update MAC address tables.

And this message appears on R2

```bash
*Sep  3 21:32:58.540: %HSRP-5-STATECHANGE: GigabitEthernet2/0 Grp 1 state Standby -> Active
```

If we use traceroute on PC1 to reach R3, we will see the following
```bash
traceroute to 192.168.122.250 (192.168.122.250), 30 hops max, 60 byte packets
 1  10.0.1.252 (10.0.1.252)  9.968 ms  9.959 ms  9.949 ms
 2  203.0.113.6 (203.0.113.6)  17.941 ms  17.936 ms  17.915 ms
```


Now we will bring back R3 and see what happens

R2 will enter Speak adn Standby modes and gives up its position to R3

```bash
*Sep  3 21:41:37.880: %HSRP-5-STATECHANGE: GigabitEthernet2/0 Grp 1 state Active -> Speak
*Sep  3 21:41:49.056: %HSRP-5-STATECHANGE: GigabitEthernet2/0 Grp 1 state Speak -> Standby
```

And R3 will send gratuitous ARP replies to update switches MAC address tables

![ccna-hsrp-3.png](ccna-hsrp-3.png)

And PC1 again uses R3 to reach R1

```bash
traceroute to 192.168.122.250 (192.168.122.250), 30 hops max, 60 byte packets
 1  10.0.1.253 (10.0.1.253)  12.304 ms  12.284 ms  12.268 ms
 2  203.0.113.2 (203.0.113.2)  22.438 ms  22.592 ms  22.584 ms
```


## Conclusion

This lab demonstrated the configuration and operation of HSRP with OSPFv2. We observed:
- Transparent failover between active and standby routers.
- Proper advertisement of virtual IP/MAC addresses.
- Automatic recovery with preemption enabled.