# OPNsense 26.7 validation

The browser converter was tested with synthetic pfSense-format XML and CSV. Up to seven disposable OPNsense 26.7 amd64 virtual machines ran across the test series in QEMU on isolated virtual links. No customer backup, production network, live DNS provider or physical router was involved. The lab used the official nano image with signature and checksum verification.

## What ran

| Scenario | Result | What remains to verify |
|---|---|---|
| WireGuard between two restored routers | Both booted, assigned wg0 to OPT1, completed a handshake and returned 156 of 156 ICMP probes across 52 batches. The first and last batches were 48 minutes 59 seconds apart. There were 23 distinct nonzero latest-handshake timestamps. | Client interoperability, site routing, WAN policy, roaming, DNS, MTU and failover on the actual network. |
| LAN and VLAN | A third router booted with the expected static IPv4 and IPv6 LAN addresses. VLAN 23 was active on the intended parent, assigned to OPT2 with its own IPv4 address. | Physical trunks, switch tagging, client access and isolation. |
| Dnsmasq | The daemon started and its syntax check passed. Its generated config included a reservation, two IPv4 ranges, 7,200-second leases, the router, two DNS addresses and a domain. The original single LAN pool was replaced by explicit selection. | Actual client lease negotiation, renewals and coexistence with router advertisements. |
| Host overrides | Direct Dnsmasq queries worked on port 53053. Unbound initially returned NXDOMAIN on port 53. After routing the host overrides into Unbound, opting into publication and restarting the service, all eight local A and AAAA queries for two hostnames and two aliases returned the intended addresses on port 53. | A client query on each network, DNSSEC, split DNS, search domains and upstream forwarding. |
| Kea, VPNs, NAT and services | OPNsense accepted the staged backups. The lab checked Kea subnets and reservations, firewall and NAT records, generated OpenVPN certificate and TLS references, IPsec authentication and proposals, CARP, proxy ARP, portal exemptions and relays with native model validation. | These checks do not demonstrate live Kea leases, firewall equivalence, CARP failover, captive login or relay traffic. |

## Additional 26.7 checks

- A second pair of synthetic inputs included assigned WireGuard, an OpenVPN TLS server and client, and IPsec IKEv2. Both conversions produced 12 additions without skips. The lab generated a temporary CA, two certificates, private keys, a TLS crypt key and a shared IPsec secret. Each merged configuration passed all 32 native model checks, including Radvd.
- The lab explicitly enabled the OpenVPN instances and IPsec connections and children before restore. The targets already allowed the specific test traffic. OpenVPN assigned 10.70.0.2 and answered pings to 10.70.0.1. IPsec required the global service switch and lab routes to the opposite subnet because the isolated segment lacked a default gateway. IKEv2 established with AES-256, SHA-256 and group 14. ESP used AES-128-GCM. Encrypted packet counters advanced in both directions on the first three successful probes.
- An IPv6 fixture exercised static /64 suffixes, a Kea delegation pool, an in-subnet reservation prefix, router advertisements, IPv4 and IPv6 relays on one interface and an Unbound ACL. All 32 models passed after fixing the reservation prefix check. A separate NAT fixture with a linked range, outbound IPv4 and IPv6, prefix translation and subnet 1:1 passed the same model checks. These are configuration checks only.

### Traffic and combined imports

The three tunnels ran side by side for 45 rounds at one-minute intervals. Every round sent three ICMP probes per tunnel from the client router. WireGuard, OpenVPN and IPsec each returned **135 of 135**. The samples recorded 22 distinct WireGuard handshake timestamps, three IKE associations and five installed ESP associations across rekeys. A later check in the reverse direction returned three of three on each tunnel. This used a fixed pair of routers on an isolated network. Internet NAT traversal, mobile clients and external authentication remain untested.

The lab also applied five CSV tables in sequence to a 26.7 backup with test subnets. Both Kea reservation types, Unbound hosts, a gateway and a route were merged. Adding the limiter and IPv6 syslog fixture produced a restore that passed all 32 model checks. Hardware-specific bridge and link aggregation extensions received synthetic browser tests only.

The dynamic IPv6 test passed all 32 model checks. After a reboot, the generated DHCPv6 client configuration requested a /56 delegation without an IA-NA address. The LAN entry used the expected interface, SLA ID 12 and SLA length 8. The lab had no upstream ISP, so prefix acquisition and renewal remain unverified.

## Method and limits

1. The lab exported a fresh target XML from each guest and generated backup input with the same browser converter distributed here. A PHP harness called the [core restoreBackup method](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/library/OPNsense/Core/Config.php) inside each guest. This exercises the configuration restore path without driving the graphical upload form.
2. The two WireGuard targets already had narrowly scoped permissions for the test tunnel UDP port and tunnel pings. The isolated WAN used documentation addresses, with bogon blocking removed for that segment. Source data included generated keys, a preshared key, an assigned tunnel and an endpoint. Key import, assignment, automatic routes and activation were selected. Each conversion produced nine additions and zero skips. The final browser build was run again on both inputs after adding the key-pair check.
3. The third guest was reused for different configurations. A clean backup passed all 31 model checks. The Dnsmasq and Kea home network fixtures and the CARP, portal and relay fixture also passed all 31 checks. More complex fixtures with firewall aliases or interface groups passed 30 of 31 checks each. The details below explain the remaining warnings.
4. The harness ran PHP model validation with full checks enabled. After repeated restores it refreshed model caches to prevent stale UUID references. Interface groups required registration with the normal OPNsense plugin mechanism before firewall interface options included the new group. A boot performs registration.
5. Full-model validation reported name errors for OPNsense-generated double-underscore network aliases. Creating a host alias through OPNsense's own model reproduced the warnings, while validation of the new entry returned zero errors. The group check also reported missing members on the built-in openvpn, enc0 and wireguard groups and a name warning for enc0. The imported group and its rule had no remaining errors after registration. Check the target UI on the exact release being deployed.
6. Optional plugin mappings for Wake-on-LAN, Dynamic DNS and SNMP were tested against model files and synthetic records. Those plugins were absent on the base image. The lab did not contact providers or authenticate real credentials.

## CSV field checks

The [CSV regression suite](csv_checks.py) reads the reference and runs each [public sample](examples/) through the browser converter. It checks 64 layout-specific fields and 45 alternative header spellings. It compares output values at the documented OPNsense paths, checks subnet references, verifies the disabled flag and checks the standalone Dnsmasq CSV. Gateway and route samples run in order so the route uses the previously imported gateway. The URL table example stays disabled and the test makes no feed request.

These checks used synthetic inputs. They verify conversion behavior. The native restore and tunnel tests above cover their stated configurations only.

## Additional OPNsense 26.7 service checks

The new [service fixtures](service_checks.py) use synthetic data. The live checks ran on isolated pairs of OPNsense 26.7 virtual machines with no ISP or production LAN attached. Each test started from a lab backup. Some cases required manual service activation after conversion. The 32 native model checks cover the installed model classes. They do not exercise every legacy field or optional plugin.

| Test | Observed result | Remaining checks |
|---|---|---|
| Kea IPv4 reservations | After disabling competing DHCP and enabling Kea, a peer received 10.83.0.25, a 180-second lease, both DNS servers, the gateway and the per-device domain and next-server values. The reservation overrode the subnet defaults. Across 49 samples over 48 minutes there were 33 distinct scheduled renewal times. Every sample matched all six lease checks, resolved the test host and received three ping replies. | Test real clients, IPv6 and PXE boot. This test used a MAC reservation. |
| Numbered DHCPv4 options | Kea started with all seven subnet options and both linked device options. A second peer obtained the reserved address, time offset of −3600 seconds and MTU of 1492. Its DHCPINFORM requested codes 2, 26, 39, 43, 44, 46, 224 and 225. The ACK matched all eight expected byte strings, including the device override for code 44. | Verify the meaning of vendor data, client requests and behavior on other DHCP implementations. |
| Certificate revocation | A synthetic signed list survived restore. The OpenVPN instance referenced the correct list and issuer. OPNsense’s installed X.509 parser loaded the list, and OpenSSL verified the signature and found revoked serial 017B. | Verify expiry and updates. A revoked-client handshake was outside this test. |
| Kea DHCPv6 search domains | The native subnet generator produced a domain-search option containing both source domains in order. The Kea DHCPv6 configuration check passed. | Check advertisements, prefix delegation and actual client behavior. |
| Unbound | The restored resolver answered a local A query. The generated files included DNSSEC validation, version hiding, key prefetch, strict query name minimisation and TTL bounds of 20 and 3600 seconds. | Check public DNSSEC, upstream access and split DNS. |
| Linked port forward | A synthetic peer could reach neither ICMP echo nor the UDP forward before activation. After enabling the two imported records, all 11 one-minute samples returned three ping replies and the expected DNS answer on UDP 1053. Direct UDP 53 timed out each time. The generated filter included the source restriction and no-sync. | The lab removed bogon and private-network blocking for test addresses and explicitly enabled a resolver ACL. Preserve the policy required on a real WAN. |
| PPPoE | After reboot the target created pppoe0, started mpd5 and generated the expected port, provider, synthetic login and MTU. | No ISP authentication, IPv6 delegation or internet connectivity was attempted. |
| OpenVPN client overrides | With test certificates and the staged overrides enabled in memory, the native lookup returned the intended tunnel address, client route and block flag. The unrelated server lookup returned no client address. | Test an actual session, authentication, routed networks and rejection of blocked clients before cutover. |
| IPsec and filter options | All 32 native model checks passed for the VPN and policy fixtures, including the new peer-detection, encapsulation and marking fields. | Confirm negotiation, recovery timing and packet markings on the intended hardware. |

## Repeating the checks

Run `python3 -B test.py` with Python, Chromium and Playwright installed. The [development instructions](README.md#optional-model-checks) describe the optional upstream XML model check. The browser suite includes CSV and XML downloads, field counts, private-data exclusions, collision handling, UUID relations, option reset and a mobile-width sample conversion without network requests. The managed test browser blocked direct file navigation, so the offline layout test loaded the HTML from memory. Full browser XML tests used loopback HTTP.

The browser suite does not install or start virtual machines. To repeat the router checks, use disposable systems, fresh backups, a separate management console, known test peers and a physically isolated network. Review the generated comparison before restore. Confirm assignments and reachability first, then check the running services, test both allowed and blocked traffic, and prove rollback before cutover.

## Additional service and policy tests

These tests used synthetic [migration fixtures](migration_checks.py) and OPNsense 26.7. The live validator covered the previous 32 classes plus Core Hasync. LLDP, Net-SNMP and Zabbix Agent were checked in the browser against their plugin models and templates. Those plugins were absent on the lab routers.

- The administration and logging fixture passed all 33 native model checks. Check application coverage and the local user database before activation.
- The portal fixture passed all 33 checks with local authentication, last-login policy and the zone disabled. Client sign-in was outside this check.
- The tagged WAN boot created VLAN 101 with priority 3 on vtnet1. The client created pppoe0 and started mpd5. Its configuration used the VLAN, provider, test login and selected MTU. No internet or ISP connection was present.
- Testing against disabled VPN services initially found three unregistered group interfaces. The converter now skips those groups unless the associated service is enabled. The fixture with the active VPN configurations passed all 33 checks. Group rules stayed disabled.
- The shaper fixture passed 33 checks. After manual activation and reboot, the router reported a 20 Mbit/s pipe, a weighted queue of 75 and a matching UDP classifier with DSCP EF and destination ports 10000–11000.
- The NAT fixture passed all 33 model checks in memory. It includes a no-redirect exemption, two disjoint TCP source ranges sharing one outside port, a UDP forward and portless GRE and ESP rules. Browser regressions cover intersecting ranges and duplicate imports. This check does not establish end-to-end reachability.
- The DHCP pool fixture restored successfully and passed all 33 model checks. OPNsense generated JSON that passed both `kea-dhcp4 -t` and `kea-dhcp6 -t`. The IPv4 range from .100 through .150 became .101–.119 and .122–.149 after excluding three fixed addresses and an IP alias. Kea set `match-client-id` to false. The IPv6 pool split at the reserved address `2001:db8:5::120`. Client lease negotiation remains untested.

## Failover and traffic classification

Two restored routers shared CARP address `10.71.0.10` with VHID 41. Unicast pfsync used version 1400 over a dedicated virtual OPT link between `10.72.0.1` and `10.72.0.2`. The lab operator enabled the imported peer-only firewall rule before reboot. Six temporary CARP demotions triggered six transfers to the backup and six returns.

- At all 48 observations over 47 minutes, both routers showed the expected roles, shared address and `syncok` status. The active router sent one ICMP probe per observation to a different unused address. Both state tables contained the same probe identifier each time.
- **An unresolved pfsync issue remains.** The failed state lookup/insertion counter in `netstat -s -p pfsync` rose from 4 to 35 on each router. The probes measured state creation. The unused addresses could not reply. This test leaves established client session continuity and packet loss during failover unverified.

### Established TCP connection across failovers

Four isolated OPNsense 26.7 guests provided a client, two routers and an echo server. The routers shared CARP addresses on both sides and synchronized states over a dedicated link. The lab enabled peer and TCP rules and disabled outbound NAT for this routed test.

- **One connection carried 4,857 of 4,857 numbered messages over 42 minutes.** The client compared each reply byte for byte, with no application retry or reconnect. Seven controlled demotions moved the primary role to the other router, followed by seven returns. The longest measured round trip was 157.4 ms.
- Both routers showed their expected CARP roles on both interfaces, `syncok` and the established TCP state at all 42 observations. The failed state lookup/insertion count rose from 7 to 15 on each. This remains unexplained. TCP can retransmit lost packets. This run cannot establish zero packet loss, continuity through a sudden power failure or behavior with NAT.

### Traffic classification

On a separate isolated pair, the lab operator enabled the staged pipe, queue and classifier. Across 21 rounds over 20 minutes, the IPFW counter increased for all 210 EF-marked UDP packets to port 10555. It stayed unchanged for 210 best-effort packets to the same port and 210 EF packets to port 12000. The test measured classification only. Verify actual throughput and queue behavior under load before deployment.

## Routing, failover groups and WireGuard next hops

The first group test failed because OPNsense excludes disabled gateways from the member list. The converter now skips groups with unavailable members. On a disposable OPNsense 26.7 router, restoring the [routing fixture](migration_checks.py) with network changes, WAN blocks, upstream selection and static gateway activation selected passed all 33 model checks. The group had two active tier-one members with sticky round-robin and a disabled policy rule. This validates the configuration structure. It does not measure provider failover or external reachability.

The [pfSense gateway form](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/system_gateways_edit.php) specifies milliseconds. The [OPNsense dpinger plugin](https://github.com/opnsense/core/blob/26.7/src/etc/inc/plugins.inc.d/dpinger.inc) passes seconds for probe, loss and averaging intervals. The test checked that 2000, 5000 and 60000 become 2, 5 and 60. Fractional seconds and incompatible averaging windows were left for review.

A WireGuard gateway on a disabled OPT assignment failed interface validation. Importing the active assignment, a disabled IPv4 gateway and the matching WireGuard next hop passed all 33 checks in a dedicated fixture. A broader fixture containing a user alias passed 32 of 33 checks. Full alias validation flagged generated names such as `__wan_network` and `__opt1_network`, which were absent from the converter output. That combination remains unresolved. Check policy routing on a real tunnel separately from the earlier handshake test.

## Additional NAT checks

The translation fixture passed all 33 native model checks in memory on OPNsense 26.7. It included a hybrid NAT selection, paired IPv4 and IPv6 rules with tags, static translation pools for each family and a disabled ICMP rule targeting the firewall. Regression checks cover mixed families, unaligned addresses, conflicting dual-stack imports, endpoint-independent NAT, unsupported pool options and targets with existing rules. These tests leave live translation behavior and order for a separate network test.

## DNS settings and static neighbors

The DNS settings fixture passed all 33 checks after restore on a separate OPNsense 26.7 guest. The neighbor fixture passed 34 in-memory checks, including Interfaces Neighbor. Browser checks include changed ports, WAN and wildcard listener rejection, cache sizing, duplicate neighbors, router addresses, broadcast and off-link IPs.

A separate in-memory run checked 21 synthetic merges with the same 33 native models. Eighteen passed all checks. Two combined home network fixtures triggered generated network alias name errors. The routing and interface group fixture triggered missing group members and a reference to a group that was unavailable to the live interface list. The in-memory check does not register new interfaces with the running operating system. Review these combinations after a full restore before relying on them.

After boot, the resolver guest answered the two expected test records through Unbound on port 53 and Dnsmasq on port 53053. All 40 recorded DNS checks passed across five rounds, using both TCP and UDP on loopback and the LAN address. Unbound generated the selected 10m message and 20m RRset caches. Dnsmasq emitted strict ordering, single-label filtering, private reverse filtering and interface binding directives.

## GRE and GIF devices

The tunnel fixture passed all 36 in-memory checks on OPNsense 26.7, including the GRE, GIF and Neighbor models. The fixture included new OPT assignments, IPv4 over GRE, IPv6 over GIF and disabled rules for protocol numbers 4 and 41. Browser tests reject occupied assignments, duplicate devices, invalid addresses, mixed inner families and unsupported flags.

Two isolated routers each passed 36 checks after restoring the converted XML. Both installed the permanent ARP entry for `192.168.1.44` and brought up GRE and GIF. Three IPv4 probes in each direction crossed GRE successfully. **Both routers selected GRE as their default IPv4 route in the absence of an upstream gateway.** Verify default routes before exposing either side to client traffic.

A fresh pair of guests restored the same configurations after the lab enabled only the peer and probe rules for the test and disabled outbound NAT. Each router passed all 36 checks. Over four rounds, each router sent three probes through each tunnel per round.

| Tunnel | East to west | West to east |
|---|---:|---:|
| IPv4 over GRE | 12/12 | 12/12 |
| IPv6 over GIF with LINK1 | 12/12 | 11/12 |

Both routers retained the permanent ARP mapping in all four rounds. The missed GIF reply was in the first round. A follow-up test from west to east delivered 100 of 100 IPv6 probes without changing the configuration. The west guest also flagged a duplicate automatically generated link-local address on GIF. These guests used copies of one base configuration. The cause of the lost reply is unknown. Check link-local addresses, routes and traffic in both directions on the intended hardware.

## Dynamic DNS account tests

Browser tests exercised 15 provider names and aliases, ten IPv6 variants, two orders of mixed address families for one hostname, ambiguous duplicates and credential exclusions. The plugin [model](https://github.com/opnsense/plugins/tree/master/dns/ddclient/src/opnsense/mvc/app/models/OPNsense/DynDNS) and [address checks](https://github.com/opnsense/plugins/blob/master/dns/ddclient/src/opnsense/scripts/ddclient/lib/address.py) describe the service fields and check methods. The lab did not install this plugin or send any external update.

## DHCPv6 client identity, OpenVPN and WireGuard routing

The browser suite checks four DUID formats, an incorrect length prefix, invalid hardware types and ID lengths, missing options, an existing target ID, another DHCPv6 client, global IPv6 disablement and a failed prefix assignment. It checks that the ID stays out of the field comparison and conversion messages. An ID is sensitive and remains in the merged restore when selected.

The OpenVPN fixtures exercise server certificate depth, explicit and default values, dynamic client and server IPs, ToS, username matching and username as common name. These profiles stay disabled. The operator must review local accounts and test both accepted and rejected users. The WireGuard cases reject a split IPv4 default and a three-prefix IPv6 default. An overlapping set with gaps remains eligible. The routing check covers the newly imported peer prefixes. Compare them with the live routing table before activation.

Three synthetic merges each passed all 37 native in-memory model checks on OPNsense 26.7. One contained a WAN DHCPv6 Ethernet DUID, no-release and offload settings. The other two used OpenVPN with a single Local Database backend, one with required client certificates and one with password-only client access. An earlier fixture failed because username as common name requires an authentication backend. The converter now skips user-authenticated servers with a missing, external or mixed backend. No ISP lease or user login was tested in this run.

## Full-tunnel routing and translated failover on 26.7

- **WireGuard default route.** The lab manually enabled the staged instance, peer, service and interface in a test copy. Both restored machines passed all 37 model checks. OPNsense installed two IPv4 /1 routes on wg0. All 39 observations over 38 minutes routed the remote test address via wg0 and the fixed peer endpoint via the directly connected WAN. All 156 ICMP probes to the remote loopback returned and the handshake timestamp took 19 distinct values. This checks the routed tunnel on isolated links. Internet egress, roaming and IPv6 full tunnels remain untested. A separate /32 nonlocal gateway merge passed model checks with its gateway disabled.
- **CARP with outbound NAT.** Two routers shared inside and outside addresses with a separate pfsync link. The lab enabled the imported TCP rules and outbound translation to the outside CARP address. The isolated echo server accepted TCP only from that address. One client connection carried 4,727 consecutive numbered exchanges over 41 minutes during seven demotions and seven returns. The maximum measured round trip was 149.4 ms. Both routers showed the expected roles, syncok and an established state at all 41 observations. Failed state lookup counters rose from 0 to 7 and 2 to 9. TCP may retransmit and the counter increases remain unexplained. Test sudden failure and your own rules separately.
- **QinQ and rules.** A seventh restored guest passed 37 model checks and booted with outer tag 200 (802.1ad) and active inner tag 45 (802.1Q) assigned to OPT2 at 10.45.0.1/24. Physical trunk traffic was untested. The lab enabled selected rules in an isolated test copy. The generated rules contained UDP multiple timeout 220, combined TCP established and UDP multiple timeouts of 90, and floating blocks for both families and transports.
- **Outbound pool limitation.** On the initial 26.7 image, the restored XML retained both algorithm fields and passed native model checks. The generated NAT rules lacked the source-hash and sticky random options. Comparing release models showed the fields first appear in 26.7.4. The converter now rejects older filter versions and requires operator confirmation of support. Pool distribution on an updated appliance remains untested.
- **Resolver and DHCP client.** The restored Unbound configuration passed its syntax check. The generated advanced.conf included stale responses, TTLs of 15 and 600, extended statistics, discard timeout 1900 and negative cache limit 300. The native DHCP client configuration generator produced all six requested timers, request and require lists, hostname and synthetic client and class identifiers. No ISP lease or upstream DNS behavior was tested.
