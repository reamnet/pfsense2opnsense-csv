# Portshift conversion checklist

This table matches all **82 entries** in [conversion-coverage.csv](../conversion-coverage.csv) to the browser converter. The numbers match the [CSV](Portshift-comparison.csv) and [Excel workbook](Portshift-comparison.xlsx). Row 1 is the first data row after the header.

| Status | Entries | What this means |
|---|---:|---|
| Mapped | 39 | A tested CSV field in one of 7 layouts. The same header may occur in several layouts. |
| Unmapped | 1 | One catch-all entry for unrecognized CSV columns. |
| Partial | 40 | XML sections with some implemented settings. Review the remaining items below. |
| Separate export | 2 | Vouchers and graph history have separate outputs outside the restore. |

## How to read the results

The reference combines individual CSV fields and whole XML sections. These counts cannot measure the percentage of a router that will migrate. For a specific backup, select **Review conversion** in the [app](../index.html) and **Download field comparison CSV**. Inspect every row with a nonzero review count and the list of skipped records. A mapped value can still require manual activation.

The [browser tests](../csv_checks.py) read the seven synthetic examples below, check the XML destinations and try each listed alternative header. For example, `ip`, `ipaddr` and `ipaddress` are alternatives for a single field. Supply just one spelling in a file. Blank optional values and unsupported input combinations can behave differently from the examples.

Use **one layout per file**. All layouts except Dnsmasq require the destination XML. For a full migration, use both routers’ XML backups. See the [migration guide](../README.md) and [OPNsense 26.7 lab results](../LAB-VALIDATION.md).

## DHCP reservation

Use the default Dnsmasq destination. Without a target backup the app produces a Hosts CSV.

[Example CSV](../examples/dnsmasq.csv) · Converter [L255](../index.html#L255), [L4005](../index.html#L4005)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 1 | `mac` or `macaddress` or `hwaddr` or `hwaddress` | Required | Mapped | hw_address | `dnsmasq/hosts/hwaddr` | Unicast MAC |
| 2 | `ip` or `ipaddr` or `ipaddress` | Required | Mapped | ip_address | `dnsmasq/hosts/ip` | IPv4 only |
| 3 | `hostname` or `host` | Optional | Mapped | hostname | `dnsmasq/hosts/host` | Single hostname label |
| 4 | `domain` | Optional | Mapped | domain | `dnsmasq/hosts/domain` | Requires a valid hostname |
| 5 | `descr` or `description` | Optional | Mapped | description | `dnsmasq/hosts/descr` | Optional description |
| 6 | `disabled` | Optional | Mapped | Row excluded | Skip the row | Disabled reservations are excluded |

## Firewall alias

The sample URL is a placeholder. Replace it with a verified HTTPS feed before use. URL aliases start disabled.

[Example CSV](../examples/aliases.csv) · Converter [L255](../index.html#L255), [L3954](../index.html#L3954)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 7 | `name` | Required | Mapped | Requires XML | `OPNsense/Firewall/Alias/aliases/alias/name` | Unique alias name |
| 8 | `type` | Required | Mapped | Requires XML | `OPNsense/Firewall/Alias/aliases/alias/type` | host, network, port, mac, url or urltable |
| 9 | `address` or `content` | Required | Mapped | Requires XML | `OPNsense/Firewall/Alias/aliases/alias/content` | Same-type lists flattened or single unauthenticated HTTPS feed |
| 10 | `descr` or `description` | Optional | Mapped | Requires XML | `OPNsense/Firewall/Alias/aliases/alias/description` | Optional description |
| 11 | `updatefreq` | Required for urltable | Mapped | Requires XML | `OPNsense/Firewall/Alias/aliases/alias/updatefreq` | Refresh in days, URL tables start disabled |
| 12 | `disabled` | Optional | Mapped | Row excluded | Skip the row | Disabled aliases are excluded |

## Kea IPv4

Select Kea for DHCPv4. The example needs an existing subnet for 192.168.1.0/24 on lan.

[Example CSV](../examples/kea4.csv) · Converter [L255](../index.html#L255), [L2466](../index.html#L2466)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 13 | `interface` or `iface` | Required | Mapped | Requires XML | `OPNsense/Kea/dhcp4/reservations/reservation/subnet` | Selects a unique existing subnet using the address and interface |
| 14 | `mac` or `macaddress` or `hwaddr` or `hwaddress` | Required | Mapped | Requires XML | `OPNsense/Kea/dhcp4/reservations/reservation/hw_address` | Unicast MAC |
| 15 | `ip` or `ipaddr` or `ipaddress` | Required | Mapped | Requires XML | `OPNsense/Kea/dhcp4/reservations/reservation/ip_address` | IPv4 in target subnet |
| 16 | `hostname` or `host` | Optional | Mapped | Requires XML | `OPNsense/Kea/dhcp4/reservations/reservation/hostname` | Single hostname label |
| 17 | `descr` or `description` | Optional | Mapped | Requires XML | `OPNsense/Kea/dhcp4/reservations/reservation/description` | Description |
| 18 | `disabled` | Optional | Mapped | Requires XML | Skip the row | Disabled reservations are excluded |

## Kea IPv6

Use a full IPv6 address. The example needs an existing 2001:db8:5::/64 subnet on lan. An out-of-subnet prefix is skipped separately.

[Example CSV](../examples/kea6.csv) · Converter [L255](../index.html#L255), [L2565](../index.html#L2565)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 19 | `interface` or `iface` | Required | Mapped | Requires XML | `OPNsense/Kea/dhcp6/reservations/reservation/subnet` | Selects a unique existing subnet using the address and interface |
| 20 | `duid` | Required | Mapped | Requires XML | `OPNsense/Kea/dhcp6/reservations/reservation/duid` | Hexadecimal DUID |
| 21 | `ipaddrv6` or `ipv6` or `ip6address` | Required | Mapped | Requires XML | `OPNsense/Kea/dhcp6/reservations/reservation/ip_address` | Full IPv6 address in target subnet |
| 22 | `hostname` or `host` | Optional | Mapped | Requires XML | `OPNsense/Kea/dhcp6/reservations/reservation/hostname` | Single hostname label |
| 23 | `descr` or `description` | Optional | Mapped | Requires XML | `OPNsense/Kea/dhcp6/reservations/reservation/description` | Description |
| 24 | `pdprefix` | Optional | Mapped | Requires XML | `OPNsense/Kea/dhcp6/reservations/reservation/prefix` | In-subnet delegated prefix |
| 25 | `disabled` | Optional | Mapped | Requires XML | Skip the row | Disabled reservations are excluded |

## Unbound host

Hosts start disabled unless publication is selected and Unbound is enabled. Quote comma-separated address lists.

[Example CSV](../examples/unbound.csv) · Converter [L255](../index.html#L255), [L1668](../index.html#L1668)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 26 | `host` or `hostname` | Required | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/hostname` | Hostname label or blank for zone apex |
| 27 | `domain` | Required | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/domain` | DNS zone |
| 28 | `ip` or `ipaddr` or `ipaddress` | Required | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/server` | A or AAAA, quote comma-separated lists |
| 29 | `descr` or `description` | Optional | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/description` | Description |
| 30 | `disabled` | Optional | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/enabled` | Disabled records stay disabled even if publishing is selected |

## Gateway

The new gateway starts disabled. Check the next hop before activating it.

[Example CSV](../examples/gateways.csv) · Converter [L255](../index.html#L255), [L1053](../index.html#L1053)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 31 | `name` | Required | Mapped | Requires XML | `OPNsense/Gateways/gateway_item/name` | Unique gateway name |
| 32 | `interface` or `iface` | Required | Mapped | Requires XML | `OPNsense/Gateways/gateway_item/interface` | Assigned logical interface |
| 33 | `gateway` | Required | Mapped | Requires XML | `OPNsense/Gateways/gateway_item/gateway` | IPv4 or IPv6 next hop |
| 34 | `monitor` | Optional | Mapped | Requires XML | `OPNsense/Gateways/gateway_item/monitor` | Same family as gateway |
| 35 | `weight` | Optional | Mapped | Requires XML | `OPNsense/Gateways/gateway_item/weight` | Integer 1 to 10 |
| 36 | `descr` or `description` | Optional | Mapped | Requires XML | `OPNsense/Gateways/gateway_item/descr` | Description |

## Static route

Use a target containing the named gateway. The example references OFFICE from the gateway example. Routes start disabled.

[Example CSV](../examples/routes.csv) · Converter [L255](../index.html#L255), [L1804](../index.html#L1804)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 37 | `network` | Required | Mapped | Requires XML | `staticroutes/route/network` | IPv4 or IPv6 CIDR |
| 38 | `gateway` | Required | Mapped | Requires XML | `staticroutes/route/gateway` | Existing matching gateway name |
| 39 | `descr` or `description` | Optional | Mapped | Requires XML | `staticroutes/route/descr` | Description |

## Other CSV columns

**40. All other columns — Unmapped.** Column names and counts appear in the field comparison. Other table layouts are rejected. Converter [L255](../index.html#L255), [L313](../index.html#L313).

## XML section comparison

The first 26 rows here cover the pfSense backup menu. The remaining rows cover additional XML sections. The XML keys identify the source sections. Code links point to an implementation entry point. WireGuard is in the Package Manager row.

| # | Section and XML key | Status | Implemented | Remaining work or limits | Code |
|---:|---|---|---|---|---|
| 41 | Aliases (`aliases`) | Partial | Host, network, port and MAC lists. Same-type nesting is flattened. HTTPS URL and URL table feeds from url, aliasurl or address start disabled. | Check refresh intervals. Rebuild authenticated and dynamic tables. | [L3954](../index.html#L3954) |
| 42 | Captive Portal (`captiveportal`) | Partial | Disabled zones, interfaces, timeouts, local database authentication, multiple or last-login policies, HTTPS hostname, optional certificate, unrestricted pass MACs and bidirectional IP exemptions. | Review external authentication, blocked clients, direction, bandwidth, pages and rules. | [L2882](../index.html#L2882) |
| 43 | Captive Portal Vouchers (`voucher`) | Separate export | Separate JSON plan with zone, roll, issued count and duration. | Check remaining tickets and reissue codes. No live sessions or original codes transfer. | [L3820](../index.html#L3820) |
| 44 | Dashboard Widgets (`widgets`) | Partial | Optional root dashboard layout if empty. Common widgets only, arranged on a new grid. | Check per-user layouts manually. | [L1810](../index.html#L1810) |
| 45 | DNS Forwarder (`dnsmasq`) | Partial | Multiple addresses per host, CNAMEs and plain domain forwarding. Optional forwarding order, single-label and private reverse query restrictions, DHCP registration and strict binding for matching listeners. | Check custom directives, ports and system DNS policy. | [L1668](../index.html#L1668) |
| 46 | DNS Resolver (`unbound`) | Partial | A and AAAA overrides, aliases, plain and TLS forwards and disabled network ACLs. Optional internal listeners, outbound interfaces, DNSSEC, static registration, automatic host suppression, hardening, local zone policy, TTL, message and RRset cache sizes, stale replies and selected custom server directives. | Verify memory limits, upstream trust, automatic ACLs and wildcard records. | [L2344](../index.html#L2344) |
| 47 | DHCP Server (`dhcpd`) | Partial | IPv4 reservations, pools, leases, DNS, gateway, NTP and boot settings. Dnsmasq can replace one plain pool. Kea supports client IDs, host and subnet options, optional numbered options and splitting ranges around fixed addresses. Optional static ARP pins individual MAC reservations. | Review restricted pools, existing client ID policy and bindings. | [L1506](../index.html#L1506) |
| 48 | DHCPv6 Server (`dhcpdv6`) | Partial | Kea DUID reservations, matching /64 suffixes, address and delegated pools, optional fixed-address exclusions, leases, DNS and search domains. Disabled router advertisements include modes, timers, priorities and DNS. | Review dynamic prefixes, routes and CARP sources. | [L2373](../index.html#L2373) |
| 49 | Dynamic DNS (`dyndnses`) | Partial | Disabled os-ddclient accounts for 21 service identifiers, normalized hostnames, zones, interfaces, wildcard, TTL and optional credentials. Optional IPv6 detection via ipify for ten providers. | Review provider support, record types, tokens, account permissions and address detection before activation. | [L1921](../index.html#L1921) |
| 50 | Firewall Rules (`filter`) | Partial | Disabled IPv4, IPv6 and dual-stack rules, mapped interfaces and groups, floating interfaces with optional all-interface scope, TCP and UDP state timeouts, firewall self, named ICMP and ICMPv6 types, IP-in-IP, IPv6 encapsulation, AH, IGMP, PIM, OSPF, CARP, pfsync, SCTP without ports, states, limits, TCP flags, tags, schedules, verified gateway references, limiters, DSCP, VLAN priority, no-sync and disable-reply-to. | Review rule order, implicit access, policy routing and advanced options. | [L3618](../index.html#L3618) |
| 51 | Interfaces (`interfaces`) | Partial | Optional static IPv4 and IPv6, gateway links, WAN private and bogon blocks, WAN DHCP with optional client timers, ISP identifiers, requested options, lease rejection, DHCPv4/v6 priority and physical WAN MAC override, or single-port PPPoE, SLAAC, DHCPv6 prefix hints, prefix-only requests and tracked assignments, descriptions, MTU and MSS. Physical ports come from the target. | Verify DUID, ISP requirements, port roles and gateway status. | [L1219](../index.html#L1219) |
| 52 | IPsec (`ipsec`) | Partial | Disabled fixed-peer IKE connections, ESP tunnel selectors, AES proposals, identities, certificate links, optional PSKs, MOBIKE, forced encapsulation, DPD delay and IKEv1 timeout, rekey timers, start, close and dead-peer actions. | Verify activation, routing, lifetimes, NAT, DPD and EAP. | [L3189](../index.html#L3189) |
| 53 | Limiters (`dnshaper`) | Partial | Disabled fixed-rate pipes, queue limits, delays, buckets, host masks, schedulers, CoDel and FQ-CoDel settings, weighted queues, selected firewall links and optional one-way floating match classifiers. | Review NAT stage, ordering, schedules, masks, PIE parameters and latency. | [L1837](../index.html#L1837) |
| 54 | NAT (`nat`) | Partial | Disabled IPv4 and IPv6 forwards, ranges, GRE, ESP and ICMP, no-redirect exclusions, embedded pass and matching linked pass rules. On verified 26.7.4+ targets outbound NAT supports subnet pools with round-robin, random, sticky, bitmask or source-hash selection, round-robin host aliases, tags, inferred IPv6 and explicit dual-stack rules. Optional hybrid mode on a clean target. Subnet 1:1 and IPv6 prefix translation. | Review order, automatic rules, overlapping aliases, reflection, pool behavior and endpoint-independent translation. | [L3362](../index.html#L3362) |
| 55 | OpenVPN (`openvpn`) | Partial | Disabled TLS clients and servers with CA, certificate and revocation links, IPv4 and IPv6 networks, routes, redirect, topology, ciphers, digest, keepalive, DNS, NTP and scoped client overrides. Local Database servers, certificate depth, selected username checks, dynamic peer flags and ToS. Optional TLS keys and passwords. | Rebuild external authentication and review local users, default overrides, custom directives, key directions and shared-key designs. | [L2963](../index.html#L2963) |
| 56 | Package Manager (`installedpackages`) | Partial | WireGuard tunnels, keys, peers, addresses, MTU, keepalive, optional assignments, disabled full tunnels with a verified WAN path, automatic routes or one on-link or explicitly nonlocal policy next hop and validated activation. Disabled pfBlockerNG IPv4 and IPv6 list aliases and DNSBL domains, HTTPS feeds and simple exceptions in Unbound. Disabled HAProxy HTTP or TCP listeners, pools, static IPv4 servers and basic checks. Optional staged LLDP interfaces and passive protocols, Zabbix agent endpoints and timing, Net-SNMP metadata and IPv4 listeners. | Review WireGuard policy, DNS and default routes. Install plugins first. Rebuild encryption, custom checks, access controls and other packages. | [L632](../index.html#L632) |
| 57 | RRD Data (`rrddata`) | Separate export | Separate per-graph RRDtool XML downloads for supported dumps up to 64 MiB expanded each. | Archive separately from the router restore. | [L3820](../index.html#L3820) |
| 58 | Scheduled Tasks (`cron`) | Partial | Disabled proposals for known bogon, alias and package refresh jobs with simple schedules. | Verify equivalent actions. Custom shell commands are excluded. | [L2263](../index.html#L2263) |
| 59 | Syslog (`syslog`) | Partial | Disabled UDP destinations with IPv4 or IPv6 literals, names, ports, RFC 3164 or RFC 5424 and application filters for supported categories. | Review logging scope, service names, authentication and system categories, binding, facilities and severity levels. | [L1716](../index.html#L1716) |
| 60 | System (`system`) | Partial | Optional identity, timezone, NTP, DNS with mapped gateways, disabled users with expiry dates, groups with remapped IDs and a shorter web session timeout. Optional WAN DHCPv6 client ID, no-release and three offload disable settings. | Rebuild privileges, passwords, MFA, SSH access, remaining GUI settings and system accounts. | [L572](../index.html#L572) |
| 61 | Static routes (`staticroutes`) | Partial | Disabled IPv4 and IPv6 routes via known matching gateways. | Verify next hops. | [L1804](../index.html#L1804) |
| 62 | System tunables (`sysctl`) | Partial | Optional bounded additions for kern.ipc.somaxconn, net.inet.ip.intr_queue_maxlen and net.inet.tcp sendspace, recvspace, keepidle, keepintvl, keepcnt and msl. | Verify kernel support and defaults first. | [L2251](../index.html#L2251) |
| 63 | SNMP Server (`snmpd`) | Partial | Fill empty contact and location on a disabled os-net-snmp installation. Optional read community if blank. | Reconfigure listeners, access controls, SNMPv3, traps and write permissions. | [L2238](../index.html#L2238) |
| 64 | Traffic Shaper (`shaper`) | Partial | Disabled pipe proposals from absolute ALTQ bandwidth and weighted queues. Separate dummynet match rules can target imported limiters. | Rebuild ALTQ-specific policies and verify scheduler behavior. | [L1885](../index.html#L1885) |
| 65 | VLANs (`vlans`) | Partial | 802.1Q and 802.1ad tags and priorities on mapped parents. Optional creation of missing OPT assignments with the source enabled state and a dedicated VLAN for PPPoE. | Check trunk and switch settings. | [L849](../index.html#L849) |
| 66 | Wake-on-LAN (`wol`) | Partial | Saved MAC entries on mapped interfaces with os-wol installed. | Check against your target backup and service version. | [L1709](../index.html#L1709) |
| 67 | `gateways` | Partial | IPv4 and IPv6 next hops, forced-down flags, monitor routes, payload, whole-second intervals, thresholds, weights and optional upstream candidates. Optional activation of directly connected gateways. Groups require enabled members and support sticky round-robin. | Review default routes, sub-second timers and policy routing. | [L1053](../index.html#L1053) |
| 68 | `ca` | Partial | Optional PEM authorities with parent-first issuer resolution. | Verify fingerprints, chains and trust. CA signing keys stay excluded. | [L2845](../index.html#L2845) |
| 69 | `cert` | Partial | Optional base64 PEM certificates and selected private keys. | Verify key pairs and rebind services manually. | [L2845](../index.html#L2845) |
| 70 | `virtualip` | Partial | Optional IP aliases, simple proxy ARP and CARP with VHID, advertisements and password. | Verify failover, peers, ranges, address conflicts and synchronization in isolation. | [L2319](../index.html#L2319) |
| 71 | `bridges` | Partial | Opt-in bridges on assigned OPT ports, STP or RSTP member settings, timers, private and static ports. | Verify filtering and loops, custom port costs, priorities and mirror ports. | [L811](../index.html#L811) |
| 72 | `laggs` | Partial | Mapped spare ports, protocol, failover primary, LACP timeout and supported hash layers. | Verify switch configuration, hardware and assignments. | [L782](../index.html#L782) |
| 73 | `dhcrelay` | Partial | Disabled IPv4 relays with multiple mapped interfaces, a shared server list and agent option. | Check for DHCP service conflicts and CARP dependencies. | [L2356](../index.html#L2356) |
| 74 | `schedules` | Partial | Weekly and month/day time ranges. | Verify timezone, daylight saving, date boundaries and rule associations. | [L3313](../index.html#L3313) |
| 75 | `ifgroups` | Partial | Interface groups with assigned members and references from disabled firewall rules. Optional rules for active WireGuard, OpenVPN and IPsec groups. | Verify group ordering, tunnel membership and firewall policy. | [L1208](../index.html#L1208) |
| 76 | `dhcrelay6` | Partial | Disabled IPv6 relays with multiple interfaces, server lists and relay agent option. | Check competing servers, interface scope and CARP dependencies. | [L2356](../index.html#L2356) |
| 77 | `ppps` | Partial | Optional single-port WAN PPPoE, with or without one dedicated 802.1Q tag, provider, credentials and selected link settings on a clean DHCP WAN. May dial on restore. | Verify ISP settings and physical assignment. Rebuild multilink, shared trunks, reset schedules and advanced PPP settings. | [L965](../index.html#L965) |
| 78 | `crl` | Partial | Optional base64 PEM revocation list snapshot per issuer with OpenVPN references. | Verify signature, issuer, expiry and update process. Rebuild internal issuance and revocation management. | [L2863](../index.html#L2863) |
| 79 | `hasync` | Partial | Optional unicast firewall state synchronization over a dedicated static IPv4 OPT link. Activates on restore. | Verify physical isolation, peer trust, version, firewall rules and failover. Rebuild configuration synchronization separately. | [L2293](../index.html#L2293) |
| 80 | `gres` | Partial | Optional numbered GRE tunnels with a mapped parent, literal outer peer, one IPv4 or IPv6 inner pair and a new OPT assignment. | Review dual-stack GRE, custom flags, gateway selection and routing. | [L918](../index.html#L918) |
| 81 | `gifs` | Partial | Optional numbered GIF tunnels with IPv4 or IPv6 endpoints, ECN flag and a new OPT assignment. | Review asymmetric filtering, address overrides and routes. | [L918](../index.html#L918) |
| 82 | `qinqs` | Partial | Optional stacked VLANs with explicit C-tag or S-tag, up to 256 distinct inner 802.1Q tags per stack, mapped parents and optional missing OPT assignments. | Check automatic groups, hardware tagging, MTU and trunk configuration. | [L875](../index.html#L875) |
