# Migration coverage

For the full list matched to the converter, see [all 81 rows](exports/COMPARISON.md), the [workbook](exports/Portshift-comparison.xlsx) or the [comparison CSV](exports/Portshift-comparison.csv). The row numbers follow the order in the [source reference](conversion-coverage.csv). The field counts in this document describe the supported layouts. Each router has its own inventory.

Netgate documents [XML backup options](https://docs.netgate.com/pfsense/en/latest/backup/configuration.html). The [pfSense backup page](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/diag_backup.php) defines **26** selectable areas in build_area_list, excluding All. Each menu entry contains a variable number of settings. A full export can include additional sections, e.g. gateways, certificates, virtual IPs and bridges. Installed packages define their own schemas. There is no fixed number of fields.

The converter targets a current OPNsense XML backup. **24 areas have partial XML mappings. Two have separate exports.** This count describes areas with at least one converter. It gives no percentage of deployment readiness. Additional sections appear below. Source and target versions, existing records and plugin availability determine which entries can transfer. An unmapped field path count includes metadata and ignored fields. A mapped field may be transformed, flattened or deliberately staged disabled.

| pfSense area | XML key | Scope and remaining work |
|---|---|---|
| Aliases | `aliases` | Host, network, port and MAC lists. Same-type nesting is flattened. HTTPS URL and URL table feeds start disabled. Check refresh intervals. Rebuild authenticated and dynamic tables. |
| Captive Portal | `captiveportal` | Disabled zones, interfaces, timeouts, local database authentication, multiple or last-login policies, HTTPS hostname, optional certificate, unrestricted pass MACs and bidirectional IP exemptions. Review external authentication, blocked clients, direction, bandwidth, pages and rules. |
| Captive Portal Vouchers | `voucher` | Separate JSON plan with zone, roll, issued count and duration. Check remaining tickets and reissue codes. No live sessions or original codes transfer. |
| Dashboard Widgets | `widgets` | Optional root dashboard layout if empty. Common widgets only, arranged on a new grid. Check per-user layouts manually. |
| DNS Forwarder | `dnsmasq` | Multiple addresses per host, CNAMEs and plain domain forwarding. Optional forwarding order, single-label and private reverse query restrictions, DHCP registration and strict binding for matching listeners. Check custom directives, ports and system DNS policy. |
| DNS Resolver | `unbound` | A and AAAA overrides, aliases, plain and TLS forwards and disabled network ACLs. Optional internal listeners, outbound interfaces, DNSSEC, static registration, automatic host suppression, hardening, local zone policy, TTL, message and RRset cache sizes, stale replies and selected custom server directives. Verify memory limits, upstream trust, automatic ACLs and wildcard records. |
| DHCP Server | `dhcpd` | IPv4 reservations, pools, leases, DNS, gateway, NTP and boot settings. Dnsmasq can replace one plain pool. Kea supports client IDs, host and subnet options, optional numbered options and splitting ranges around fixed addresses. Optional static ARP pins individual MAC reservations. Review restricted pools, existing client ID policy and bindings. |
| DHCPv6 Server | `dhcpdv6` | Kea DUID reservations, matching /64 suffixes, address and delegated pools, optional fixed-address exclusions, leases, DNS and search domains. Disabled router advertisements include modes, timers, priorities and DNS. Review dynamic prefixes, routes and CARP sources. |
| Dynamic DNS | `dyndnses` | Disabled os-ddclient accounts for 21 service identifiers, normalized hostnames, zones, interfaces, wildcard, TTL and optional credentials. Optional IPv6 detection via ipify for ten providers. Review provider support, record types, tokens, account permissions and address detection before activation. |
| Firewall Rules | `filter` | Disabled IPv4, IPv6 and dual-stack rules, mapped interfaces and groups, floating interfaces with optional all-interface scope, TCP and UDP state timeouts, firewall self, named ICMP and ICMPv6 types, IP-in-IP, IPv6 encapsulation, AH, IGMP, PIM, OSPF, CARP, pfsync, SCTP without ports, states, limits, TCP flags, tags, schedules, verified gateway references, limiters, DSCP, VLAN priority, no-sync and disable-reply-to. Review rule order, implicit access, policy routing and advanced options. |
| Interfaces | `interfaces` | Optional static IPv4 and IPv6, gateway links, WAN private and bogon blocks, WAN DHCP with optional client timers, ISP identifiers, requested options, lease rejection, DHCPv4/v6 priority and physical WAN MAC override, or single-port PPPoE, SLAAC, DHCPv6 prefix hints, prefix-only requests and tracked assignments, descriptions, MTU and MSS. Physical ports come from the target. Verify DUID, ISP requirements, port roles and gateway status. |
| IPsec | `ipsec` | Disabled fixed-peer IKE connections, ESP tunnel selectors, AES proposals, identities, certificate links, optional PSKs, MOBIKE, forced encapsulation, DPD delay and IKEv1 timeout, rekey timers, start, close and dead-peer actions. Verify activation, routing, lifetimes, NAT, DPD and EAP. |
| Limiters | `dnshaper` | Disabled fixed-rate pipes, queue limits, delays, buckets, host masks, schedulers, CoDel and FQ-CoDel settings, weighted queues, selected firewall links and optional one-way floating match classifiers. Review NAT stage, ordering, schedules, masks, PIE parameters and latency. |
| NAT | `nat` | Disabled IPv4 and IPv6 forwards, ranges, GRE, ESP and ICMP, no-redirect exclusions, embedded pass and matching linked pass rules. Outbound NAT supports subnet pools with round-robin, random, sticky, bitmask or source-hash selection, round-robin host aliases, tags, inferred IPv6 and explicit dual-stack rules. Optional hybrid mode on a clean target. Subnet 1:1 and IPv6 prefix translation. Review order, automatic rules, overlapping aliases, reflection, pool behavior and endpoint-independent translation. |
| OpenVPN | `openvpn` | Disabled TLS clients and servers with CA, certificate and revocation links, IPv4 and IPv6 networks, routes, redirect, topology, ciphers, digest, keepalive, DNS, NTP and scoped client overrides. Local Database servers, certificate depth, selected username checks, dynamic peer flags and ToS. Optional TLS keys and passwords. Rebuild external authentication and review local users, default overrides, custom directives, key directions and shared-key designs. |
| Package Manager | `installedpackages` | WireGuard tunnels, keys, peers, addresses, MTU, keepalive, optional assignments, disabled full tunnels with a verified WAN path, automatic routes or one on-link or explicitly nonlocal policy next hop and validated activation. Optional staged LLDP interfaces and passive protocols, Zabbix agent endpoints and timing, Net-SNMP metadata and IPv4 listeners. Review WireGuard policy, DNS and default routes. Install plugins first. Rebuild encryption, custom checks, access controls and other packages. |
| RRD Data | `rrddata` | Separate per-graph RRDtool XML downloads for supported dumps up to 64 MiB expanded each. Archive separately from the router restore. |
| Scheduled Tasks | `cron` | Disabled proposals for known bogon, alias and package refresh jobs with simple schedules. Verify equivalent actions. Custom shell commands are excluded. |
| Syslog | `syslog` | Disabled UDP destinations with IPv4 or IPv6 literals, names, ports, RFC 3164 or RFC 5424 and application filters for supported categories. Review logging scope, service names, authentication and system categories, binding, facilities and severity levels. |
| System | `system` | Optional identity, timezone, NTP, DNS with mapped gateways, disabled users with expiry dates, groups with remapped IDs and a shorter web session timeout. Optional WAN DHCPv6 client ID, no-release and three offload disable settings. Rebuild privileges, passwords, MFA, SSH access, remaining GUI settings and system accounts. |
| Static routes | `staticroutes` | Disabled IPv4 and IPv6 routes via known matching gateways. Verify next hops. |
| System tunables | `sysctl` | Optional bounded additions for kern.ipc.somaxconn, net.inet.ip.intr_queue_maxlen and net.inet.tcp sendspace, recvspace, keepidle, keepintvl, keepcnt and msl. Verify kernel support and defaults first. |
| SNMP Server | `snmpd` | Fill empty contact and location on a disabled os-net-snmp installation. Optional read community if blank. Reconfigure listeners, access controls, SNMPv3, traps and write permissions. |
| Traffic Shaper | `shaper` | Disabled pipe proposals from absolute ALTQ bandwidth and weighted queues. Separate dummynet match rules can target imported limiters. Rebuild ALTQ-specific policies and verify scheduler behavior. |
| VLANs | `vlans` | 802.1Q tags and priorities on mapped parents. Optional creation of missing OPT assignments with the source enabled state and a dedicated VLAN for PPPoE. Check trunk and switch settings. |
| Wake-on-LAN | `wol` | Saved MAC entries on mapped interfaces with os-wol installed. |

## Additional XML sections

- **gateways** · IPv4 and IPv6 next hops, forced-down flags, monitor routes, payload, whole-second intervals, thresholds, weights and optional upstream candidates. Optional activation of directly connected gateways. Groups require enabled members and support sticky round-robin. Review default routes, sub-second timers and policy routing.
- **ca** · Optional PEM authorities with parent-first issuer resolution. Verify fingerprints, chains and trust. CA signing keys stay excluded.
- **cert** · Optional base64 PEM certificates and selected private keys. Verify key pairs and rebind services manually.
- **virtualip** · Optional IP aliases, simple proxy ARP and CARP with VHID, advertisements and password. Verify failover, peers, ranges, address conflicts and synchronization in isolation.
- **bridges** · Opt-in bridges on assigned OPT ports, STP or RSTP member settings, timers, private and static ports. Verify filtering and loops, custom port costs, priorities and mirror ports.
- **laggs** · Mapped spare ports, protocol, failover primary, LACP timeout and supported hash layers. Verify switch configuration, hardware and assignments.
- **dhcrelay** · Disabled IPv4 relays with multiple mapped interfaces, a shared server list and agent option. Check for DHCP service conflicts and CARP dependencies.
- **schedules** · Weekly and month/day time ranges. Verify timezone, daylight saving, date boundaries and rule associations.
- **dhcrelay6** · Disabled IPv6 relays with multiple interfaces, server lists and relay agent option. Check competing servers, interface scope and CARP dependencies.
- **ppps** · Optional single-port WAN PPPoE, with or without one dedicated 802.1Q tag, provider, credentials and selected link settings on a clean DHCP WAN. May dial on restore. Verify ISP settings and physical assignment. Rebuild multilink, shared trunks, reset schedules and advanced PPP settings.
- **crl** · Optional base64 PEM revocation list snapshot per issuer with OpenVPN references. Verify signature, issuer, expiry and update process. Rebuild internal issuance and revocation management.
- **hasync** · Optional unicast firewall state synchronization over a dedicated static IPv4 OPT link. Activates on restore. Verify physical isolation, peer trust, version, firewall rules and failover. Rebuild configuration synchronization separately.
- **gres** · Optional numbered GRE tunnels with a mapped parent, literal outer peer, one IPv4 or IPv6 inner pair and a new OPT assignment. Review dual-stack GRE, custom flags, gateway selection and routing.
- **gifs** · Optional numbered GIF tunnels with IPv4 or IPv6 endpoints, ECN flag and a new OPT assignment. Review asymmetric filtering, address overrides and routes.
- **ifgroups** · Interface groups with assigned members and references from disabled firewall rules. Optional rules for active WireGuard, OpenVPN and IPsec groups. Verify group ordering, tunnel membership and firewall policy.

## Checking one backup

Use **Download field comparison CSV** after a review. It counts occurrences of each XML leaf path and attribute or CSV column. A field can be mapped for some records and require review for others. The table counts a field when its converter uses it, including transformations such as new IDs and disabled staging. Metadata, unchecked options, skipped records and separate exports can all contribute to review counts. Field names may contain site-specific identifiers. Keep reports private.

The [static comparison](conversion-coverage.csv) lists all seven supported CSV layouts and the 26 menu areas plus 15 additional XML sections. A CSV export only contains the columns included by its exporter. Full migration requires full XML from each router.

### CSV coverage

The CSV table describes accepted headers for seven layouts. The two DHCPv4 layouts use the same address fields. Kea also requires an interface. The other layouts cover aliases, DHCPv6 reservations, DNS hosts, gateways and routes. Only Dnsmasq IPv4 reservations have standalone CSV output. These are table formats accepted by Portshift. An individual pfSense installation may export different columns.

## Format references and validation scope

- [Netgate backup implementation](https://github.com/pfsense/pfsense/blob/9363ac5b8651a1c7a333180425ce7719070f95f9/src/usr/local/pfSense/include/www/backup.inc) and [pfSense settings pages](https://github.com/pfsense/pfsense/tree/9363ac5b8651a1c7a333180425ce7719070f95f9/src/usr/local/www) define XML fields, including the raw DEFLATE RRD format. [WireGuard package](https://github.com/pfsense/FreeBSD-ports/tree/devel/net/pfSense-pkg-WireGuard/files/usr/local/pkg/wireguard/includes) defines its own tunnel and peer records.
- [OPNsense restore instructions](https://docs.opnsense.org/manual/backups.html) describe dependencies between areas. Start with a fresh full destination export. Existing firewall policy stays active. WireGuard can start on restore with explicit consent. It does not build a standalone router from a source file.
- [OPNsense core models](https://github.com/opnsense/core/tree/218c59f0984fc8adeffa9ed6ba746ea4c5360700/src/opnsense/mvc/app/models/OPNsense) and [plugin models](https://github.com/opnsense/plugins/tree/4a2ea01876f0b4caeb3111dfbc9bc005d67f04ba) describe the target fields. The converter checks model presence and uses Kea versions for subnet fields. Services and model paths vary between releases. Missing sections may require configuring the service or plugin first and making a new backup.
- [Dashboard controller](https://github.com/opnsense/core/blob/218c59f0984fc8adeffa9ed6ba746ea4c5360700/src/opnsense/mvc/app/controllers/OPNsense/Core/Api/DashboardController.php) uses per-user widgets. [Voucher authentication](https://github.com/opnsense/core/blob/218c59f0984fc8adeffa9ed6ba746ea4c5360700/src/opnsense/mvc/app/library/OPNsense/Auth/Voucher.php) uses a separate database. A reissue plan cannot restore active voucher codes.
- [pfSense IPv6 interfaces](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/interfaces.php) and [OPNsense 26.7 DHCPv6 client generation](https://github.com/opnsense/core/blob/26.7/src/etc/inc/interfaces.inc) encode delegation sizes as bits below /64. [Kea reservation validation](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Kea/KeaDhcpv6.php) requires reservation prefixes inside their subnet.
- [pfSense limiter options](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/shaper.inc) and the [OPNsense shaper template](https://github.com/opnsense/core/blob/26.7/src/opnsense/service/templates/OPNsense/Shaper/dnctl.conf) differ in queue parameters and masks. [OPNsense OpenVPN](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/OpenVPN/OpenVPN.php) renders role-specific TLS direction. [IPsec service configuration](https://github.com/opnsense/core/blob/26.7/src/etc/inc/plugins.inc.d/ipsec.inc) also depends on global settings.
- Release checks used [OPNsense 26.7 models](https://github.com/opnsense/core/tree/26.7/src/opnsense/mvc/app/models/OPNsense) and the [26.7 restore code](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/library/OPNsense/Core/Config.php). See [lab validation](LAB-VALIDATION.md) for the boot, traffic and backend checks and their limits.

### DHCPv4 option reference

The numbered-option switch reads pfSense `dhcpd/<interface>/numberoptions/item` and `dhcpd/<interface>/staticmap/numberoptions/item` with `number`, `type` and base64 `value`. It requires network changes, Kea IPv4 and a disabled, automatically generated Kea configuration with the 1.0.5 through 1.0.x option model. The converter links options to a matching subnet or a newly imported reservation by UUID. Clients must request them. The converter leaves forced delivery off.

| Source format | Option codes accepted |
|---|---|
| Literal IPv4 address | 4, 5, 7–11, 16, 41, 44, 45, 48, 49, 65, 68–76, 150 |
| ASCII text or quoted string | 14, 17, 18, 40, 47, 60, 64, 100, 101 |
| Unsigned 8, 16 and 32-bit integers | 8-bit for 23, 37, 46. 16-bit for 13, 26. 32-bit for 35, 38. |
| Signed 32-bit integer | 2 |
| Boolean | 36, 39 |
| Colon-delimited hex octets | 43 |
| Site-specific data using the supported types, including signed 8 and 16-bit integers | 224–248, 250–251, 253–254 |

The app encodes integer values in network byte order and limits each option to 255 bytes. Check private code meanings and vendor payloads against the clients. Configure routes, proxy discovery, per-pool options and class-specific behavior separately. The dedicated DNS, domain, NTP, router and boot fields have their own conversions. Repeated codes in the same source scope and collisions with an existing destination link require review.

### Implementation references for service settings

- [pfSense DHCP option form](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/services_dhcp.php), [service generation](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/services.inc) and [OPNsense Kea IPv4 output](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Kea/KeaDhcpv4.php).
- [pfSense WAN setup](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/interfaces.php), [OPNsense interface generation](https://github.com/opnsense/core/blob/26.7/src/etc/inc/interfaces.inc) and [Unbound templates](https://github.com/opnsense/core/tree/26.7/src/opnsense/service/templates/OPNsense/Unbound).
- [pfSense client overrides](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/vpn_openvpn_csc.php), [IPsec generation](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/ipsec.inc), [OPNsense OpenVPN model](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/OpenVPN/OpenVPN.php) and [IPsec models](https://github.com/opnsense/core/tree/26.7/src/opnsense/mvc/app/models/OPNsense/IPsec).
- [pfSense CRL form](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/system_crlmanager.php), [OPNsense CRL controller](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/controllers/OPNsense/Trust/Api/CrlController.php) and [OpenVPN revocation lookup](https://github.com/opnsense/core/blob/26.7/src/etc/inc/plugins.inc.d/openvpn.inc).

### DHCPv6 identity and VPN references

- Compare `format_duid` in [pfSense util.inc](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/util.inc) with `dhcp6c_duid_write` in [OPNsense util.inc](https://github.com/opnsense/core/blob/26.7/src/etc/inc/util.inc). The [interface settings model](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Interfaces/Settings.xml) holds the DUID without the on-disk length prefix.
- The [pfSense OpenVPN generator](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/openvpn.inc) emits both `persist-remote-ip` and `float` for dynamic peers. The [OPNsense model](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/OpenVPN/OpenVPN.xml) stores both in `various_flags`.
- The [pfSense WireGuard package](https://github.com/pfsense/FreeBSD-ports/blob/devel/net/pfSense-pkg-WireGuard/files/usr/local/pkg/wireguard/includes/wg.inc) saves allowed IPs as address and mask rows. Check the [OPNsense tunnel](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Wireguard/Server.xml) and [peer](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Wireguard/Client.xml) models separately. Automatic routes can affect traffic beyond the tunnel subnet.

### HA and monitoring references

- [pfSense HA](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/system_hasync.php) and [OPNsense HA settings](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Core/Hasync.xml). The state link and XML-RPC settings are independent.
- [pfSense syslog categories](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/syslog.inc) and [OPNsense destinations](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Syslog/Syslog.xml). The application names were checked against the 26.7 lab system.
- The pfSense package readers for [LLDP](https://github.com/pfsense/FreeBSD-ports/blob/devel/net-mgmt/pfSense-pkg-lldpd/files/usr/local/pkg/lldpd/lldpd.inc), [Zabbix](https://github.com/pfsense/FreeBSD-ports/blob/devel/net-mgmt/pfSense-pkg-zabbix-agent/files/usr/local/pkg/zabbix-agent.inc) and [Net-SNMP](https://github.com/pfsense/FreeBSD-ports/blob/devel/net-mgmt/pfSense-pkg-net-snmp/files/usr/local/pkg/net-snmp.inc) map to the [OPNsense monitoring plugins](https://github.com/opnsense/plugins/tree/4a2ea01876f0b4caeb3111dfbc9bc005d67f04ba/net-mgmt). Verify the plugin versions on your system.

### Policy references

- [pfSense NAT editor](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/firewall_nat.inc), [OPNsense destination NAT validation](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Firewall/DNat.php) and [registered pass generation](https://github.com/opnsense/core/blob/26.7/src/etc/inc/filter.lib.inc).
- [pfSense filter generation](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/filter.inc) and [OPNsense IPFW shaper template](https://github.com/opnsense/core/blob/26.7/src/opnsense/service/templates/OPNsense/IPFW/ipfw.conf).
- [pfSense captive portal](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/services_captiveportal.php) and [OPNsense duplicate session handling](https://github.com/opnsense/core/blob/26.7/src/opnsense/scripts/captiveportal/lib/db.py).
