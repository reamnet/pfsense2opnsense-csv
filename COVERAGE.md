# Migration coverage

For the full list matched to the converter, see [all 76 rows](exports/COMPARISON.md), the [workbook](exports/Portshift-comparison.xlsx) or the [comparison CSV](exports/Portshift-comparison.csv). The row numbers follow the order in the [source reference](conversion-coverage.csv). The field counts in this document describe the supported layouts. Each router has its own inventory.

Netgate documents [XML backup options](https://docs.netgate.com/pfsense/en/latest/backup/configuration.html). The [pfSense backup page](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/diag_backup.php) defines **26** selectable areas in build_area_list, excluding All. Each menu entry contains a variable number of settings. A full export can include additional sections, e.g. gateways, certificates, virtual IPs and bridges. Installed packages define their own schemas. There is no fixed number of fields.

The converter targets a current OPNsense XML backup. **24 areas have partial XML mappings. Two have separate exports.** This count describes areas with at least one converter. It gives no percentage of deployment readiness. Additional sections appear below. Source and target versions, existing records and plugin availability determine which entries can transfer. An unmapped field path count includes metadata and ignored fields. A mapped field may be transformed, flattened or deliberately staged disabled.

| pfSense area | XML key | Scope and remaining work |
|---|---|---|
| Aliases | `aliases` | Host, network, port and MAC lists. Same-type nesting is flattened. HTTPS URL and URL table feeds start disabled. Check refresh intervals. Rebuild authenticated and dynamic tables. |
| Captive Portal | `captiveportal` | Disabled zones with interface bindings, timeouts, HTTPS hostname, optional certificate, unrestricted pass MACs and bidirectional IP exemptions. Review authentication, blocked clients, direction, bandwidth, pages and rules. |
| Captive Portal Vouchers | `voucher` | Separate JSON plan with zone, roll, issued count and duration. Check remaining tickets and reissue codes. No live sessions or original codes transfer. |
| Dashboard Widgets | `widgets` | Optional root dashboard layout if empty. Common widgets only, arranged on a new grid. Check per-user layouts manually. |
| DNS Forwarder | `dnsmasq` | Multiple addresses per host, CNAMEs and plain domain forwarding. Check service bindings, existing records and advanced options. |
| DNS Resolver | `unbound` | A and AAAA host overrides, aliases, plain and TLS domain forwards, disabled network access lists. Review DNSSEC, automatic ACLs, wildcard records and service bindings. |
| DHCP Server | `dhcpd` | IPv4 reservations, domains, multiple pools, default leases and selected DNS, gateway, time and boot options. Dnsmasq can replace one plain pool with consent. Kea can create static subnets on a disabled service. Review custom options, exclusions and bindings. |
| DHCPv6 Server | `dhcpdv6` | Kea DUID reservations, suffixes on matching static /64 links, address and delegated pools, in-subnet reservation prefixes, leases and DNS. Disabled router advertisements include modes, timers, priorities and DNS. Review dynamic prefixes, routes and CARP sources. |
| Dynamic DNS | `dyndnses` | Disabled os-ddclient accounts for selected providers with zone, host, interface, wildcard, TTL and optional credentials. Check provider authentication, API tokens and address detection. |
| Firewall Rules | `filter` | Disabled IPv4, IPv6 and dual-stack rules, mapped interfaces and groups, explicit floating interfaces, selected ICMP types, states, limits, TCP flags, tags, schedules, gateways and limiters. Review ordering, implicit access, associations, policy routing and skipped advanced options. |
| Interfaces | `interfaces` | Optional static IPv4 and IPv6, gateway links, WAN DHCP, SLAAC, DHCPv6 prefix hints, prefix-only requests and tracked assignments, descriptions, MTU and MSS. Destination physical names stay in place. Verify DUID, ISP requirements, PPPoE, interface roles and gateway status. |
| IPsec | `ipsec` | Disabled fixed-peer IKE connections with ESP tunnel selectors, AES proposals, identities, certificate links, optional PSKs, DPD delay, rekey timers and explicit start and close actions. Verify service activation, routes, lifetimes, NAT and EAP. |
| Limiters | `dnshaper` | Disabled pipes with fixed rates, packet queue limits, delays, buckets, host masks, scheduler choices, CoDel and FQ-CoDel settings, weighted queues and selected rule links. Rebuild classifiers and check schedules, dual-family masks, PIE parameters and latency. |
| NAT | `nat` | Disabled IPv4 and IPv6 forwards, port ranges, embedded pass and matching linked pass rules. Outbound address and port translation, subnet 1:1 and IPv6 prefix translation. Check NAT mode, rule order, reflection and unmatched links. |
| OpenVPN | `openvpn` | Disabled TLS clients and servers with CA and certificate links, IPv4 and IPv6 networks, routes, topology, ciphers, digest, keepalive, DNS, NTP and selected flags. Optional TLS keys and passwords. Review authentication, custom options, nonstandard key directions and shared-key designs. |
| Package Manager | `installedpackages` | WireGuard tunnel and peer keys, assigned or package addresses, MTU, endpoint, keepalive and UUID links. Optional OPT assignment, routes and activation with key validation. Review policy, DNS and default routes. Other plugins require separate setup. |
| RRD Data | `rrddata` | Separate per-graph RRDtool XML downloads for supported dumps up to 64 MiB expanded each. Archive separately from the router restore. |
| Scheduled Tasks | `cron` | Disabled proposals for known bogon, alias and package refresh jobs with simple schedules. Verify equivalent actions. Custom shell commands are excluded. |
| Syslog | `syslog` | Disabled remote UDP destinations, IPv4 and IPv6 literals, DNS names, ports and RFC 3164 or RFC 5424 selection. Review binding, facilities and severity levels. |
| System | `system` | Optional identity, timezone, NTP, DNS with mapped gateways, disabled users and groups with remapped member IDs. Rebuild privileges, passwords, MFA, SSH access, GUI settings and system accounts. |
| Static routes | `staticroutes` | Disabled IPv4 and IPv6 routes via known matching gateways. Verify next hops. |
| System tunables | `sysctl` | Optional bounded additions for kern.ipc.somaxconn, net.inet.tcp.sendspace, net.inet.tcp.recvspace and net.inet.ip.intr_queue_maxlen. Verify kernel support and defaults first. |
| SNMP Server | `snmpd` | Fill empty contact and location on a disabled os-net-snmp installation. Optional read community if blank. Reconfigure listeners, access controls, SNMPv3, traps and write permissions. |
| Traffic Shaper | `shaper` | Disabled pipe proposals from absolute ALTQ bandwidth and weighted queues. Rebuild policies and verify scheduler behavior. |
| VLANs | `vlans` | 802.1Q tags and priorities on mapped parents. Optionally create missing OPT assignments with the source enabled state. Check trunk and switch settings. |
| Wake-on-LAN | `wol` | Saved MAC entries on mapped interfaces with os-wol installed. |

## Additional XML sections

- **gateways** · Disabled IPv4 and IPv6 next hops, selected monitor parameters, weights, thresholds and failover groups. Review active status, default routes and policy routing.
- **ca** · Optional base64 PEM authorities. Verify fingerprints, issuer order and trust. CA signing keys stay excluded.
- **cert** · Optional base64 PEM certificates and selected private keys. Verify key pairs and rebind services manually.
- **virtualip** · Optional IP aliases, simple proxy ARP and CARP with VHID, advertisements and password. Verify failover, peers, ranges, address conflicts and synchronization in isolation.
- **bridges** · Opt-in bridges on assigned OPT ports, STP or RSTP member settings, timers, private and static ports. Verify filtering and loops, custom port costs, priorities and mirror ports.
- **laggs** · Mapped spare ports, protocol, failover primary, LACP timeout and supported hash layers. Verify switch configuration, hardware and assignments.
- **dhcrelay** · Disabled IPv4 relays with multiple mapped interfaces, a shared server list and agent option. Check for DHCP service conflicts and CARP dependencies.
- **schedules** · Weekly and month/day time ranges. Verify timezone, daylight saving, date boundaries and rule associations.
- **dhcrelay6** · Disabled IPv6 relays with multiple interfaces, server lists and relay agent option. Check competing servers, interface scope and CARP dependencies.
- **ifgroups** · Interface groups with assigned members and references from disabled firewall rules. Verify group ordering and membership.

## Checking one backup

Use **Download field comparison CSV** after a review. It counts occurrences of each XML leaf path and attribute or CSV column. A field can be mapped for some records and require review for others. The table counts a field when its converter uses it, including transformations such as new IDs and disabled staging. Metadata, unchecked options, skipped records and separate exports can all contribute to review counts. Field names may contain site-specific identifiers. Keep reports private.

The [static comparison](conversion-coverage.csv) lists all seven supported CSV layouts and the 26 menu areas plus 10 additional XML sections. A CSV export only contains the columns included by its exporter. Full migration requires full XML from each router.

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
