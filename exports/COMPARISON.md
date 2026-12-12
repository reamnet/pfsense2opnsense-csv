# Portshift conversion checklist

This table matches all **79 entries** in [conversion-coverage.csv](../conversion-coverage.csv) to the browser converter. The numbers match the [CSV](Portshift-comparison.csv) and [Excel workbook](Portshift-comparison.xlsx). Row 1 is the first data row after the header.

| Status | Entries | What this means |
|---|---:|---|
| Mapped | 39 | A tested CSV field in one of 7 layouts. The same header may occur in several layouts. |
| Unmapped | 1 | One catch-all entry for unrecognized CSV columns. |
| Partial | 37 | XML sections with some implemented settings. Review the remaining items below. |
| Separate export | 2 | Vouchers and graph history have separate outputs outside the restore. |

## How to read the results

The reference combines individual CSV fields and whole XML sections. These counts cannot measure the percentage of a router that will migrate. For a specific backup, select **Review conversion** in the [app](../index.html) and **Download field comparison CSV**. Inspect every row with a nonzero review count and the list of skipped records. A mapped value can still require manual activation.

The [browser tests](../csv_checks.py) read the seven synthetic examples below, check the XML destinations and try each listed alternative header. For example, `ip`, `ipaddr` and `ipaddress` are alternatives for a single field. Supply just one spelling in a file. Blank optional values and unsupported input combinations can behave differently from the examples.

Use **one layout per file**. All layouts except Dnsmasq require the destination XML. For a full migration, use both routers’ XML backups. See the [migration guide](../README.md) and [OPNsense 26.7 lab results](../LAB-VALIDATION.md).

## DHCP reservation

Use the default Dnsmasq destination. Without a target backup the app produces a Hosts CSV.

[Example CSV](../examples/dnsmasq.csv) · Converter [L225](../index.html#L225), [L2840](../index.html#L2840)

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

[Example CSV](../examples/aliases.csv) · Converter [L225](../index.html#L225), [L2793](../index.html#L2793)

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

[Example CSV](../examples/kea4.csv) · Converter [L225](../index.html#L225), [L1643](../index.html#L1643)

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

[Example CSV](../examples/kea6.csv) · Converter [L225](../index.html#L225), [L1714](../index.html#L1714)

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

[Example CSV](../examples/unbound.csv) · Converter [L225](../index.html#L225), [L1101](../index.html#L1101)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 26 | `host` or `hostname` | Required | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/hostname` | Hostname label or blank for zone apex |
| 27 | `domain` | Required | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/domain` | DNS zone |
| 28 | `ip` or `ipaddr` or `ipaddress` | Required | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/server` | A or AAAA, quote comma-separated lists |
| 29 | `descr` or `description` | Optional | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/description` | Description |
| 30 | `disabled` | Optional | Mapped | Requires XML | `OPNsense/unboundplus/hosts/host/enabled` | Disabled records stay disabled even if publishing is selected |

## Gateway

The new gateway starts disabled. Check the next hop before activating it.

[Example CSV](../examples/gateways.csv) · Converter [L225](../index.html#L225), [L845](../index.html#L845)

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

[Example CSV](../examples/routes.csv) · Converter [L225](../index.html#L225), [L1193](../index.html#L1193)

| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |
|---:|---|---|---|---|---|---|
| 37 | `network` | Required | Mapped | Requires XML | `staticroutes/route/network` | IPv4 or IPv6 CIDR |
| 38 | `gateway` | Required | Mapped | Requires XML | `staticroutes/route/gateway` | Existing matching gateway name |
| 39 | `descr` or `description` | Optional | Mapped | Requires XML | `staticroutes/route/descr` | Description |

## Other CSV columns

**40. All other columns — Unmapped.** Column names and counts appear in the field comparison. Other table layouts are rejected. Converter [L225](../index.html#L225), [L283](../index.html#L283).

## XML section comparison

The first 26 rows here cover the pfSense backup menu. The last 13 cover additional XML sections. The XML keys identify the source sections. Code links point to an implementation entry point. WireGuard is in the Package Manager row.

| # | Section and XML key | Status | Implemented | Remaining work or limits | Code |
|---:|---|---|---|---|---|
| 41 | Aliases (`aliases`) | Partial | Host, network, port and MAC lists. Same-type nesting is flattened. HTTPS URL and URL table feeds start disabled. | Check refresh intervals. Rebuild authenticated and dynamic tables. | [L2793](../index.html#L2793) |
| 42 | Captive Portal (`captiveportal`) | Partial | Disabled zones with interface bindings, timeouts, HTTPS hostname, optional certificate, unrestricted pass MACs and bidirectional IP exemptions. | Review authentication, blocked clients, direction, bandwidth, pages and rules. | [L1994](../index.html#L1994) |
| 43 | Captive Portal Vouchers (`voucher`) | Separate export | Separate JSON plan with zone, roll, issued count and duration. | Check remaining tickets and reissue codes. No live sessions or original codes transfer. | [L2659](../index.html#L2659) |
| 44 | Dashboard Widgets (`widgets`) | Partial | Optional root dashboard layout if empty. Common widgets only, arranged on a new grid. | Check per-user layouts manually. | [L1199](../index.html#L1199) |
| 45 | DNS Forwarder (`dnsmasq`) | Partial | Multiple addresses per host, CNAMEs and plain domain forwarding. | Check service bindings, existing records and advanced options. | [L1101](../index.html#L1101) |
| 46 | DNS Resolver (`unbound`) | Partial | A and AAAA overrides, aliases, plain and TLS forwards and disabled network ACLs. Optional DNSSEC, static registration, hardening, local zone policy, TTL and cache settings. | Verify upstream trust, automatic ACLs, wildcard records and listener bindings. | [L1534](../index.html#L1534) |
| 47 | DHCP Server (`dhcpd`) | Partial | IPv4 reservations, pools, leases and selected DNS, gateway, time and boot options. Dnsmasq can replace one plain pool with consent. Kea supports MAC or hex client ID reservations, host and subnet settings, optional numbered options and new static subnets on disabled services. | Review exclusions, unhandled option codes and bindings. | [L1036](../index.html#L1036) |
| 48 | DHCPv6 Server (`dhcpdv6`) | Partial | Kea DUID reservations, suffixes on matching static /64 links, address and delegated pools, in-subnet reservation prefixes, leases, DNS and search domains. Disabled router advertisements include modes, timers, priorities and DNS. | Review dynamic prefixes, routes and CARP sources. | [L1563](../index.html#L1563) |
| 49 | Dynamic DNS (`dyndnses`) | Partial | Disabled os-ddclient accounts for selected providers with zone, host, interface, wildcard, TTL and optional credentials. | Check provider authentication, API tokens and address detection. | [L1309](../index.html#L1309) |
| 50 | Firewall Rules (`filter`) | Partial | Disabled IPv4, IPv6 and dual-stack rules, mapped interfaces and groups, explicit floating interfaces, selected ICMP types, AH, IGMP, PIM, OSPF, CARP, pfsync, SCTP without ports, states, limits, TCP flags, tags, schedules, gateways, limiters, DSCP, VLAN priority, no-sync and disable-reply-to. | Review rule order, implicit access, policy routing and advanced options. | [L2574](../index.html#L2574) |
| 51 | Interfaces (`interfaces`) | Partial | Optional static IPv4 and IPv6, gateway links, WAN DHCP or single-port PPPoE, SLAAC, DHCPv6 prefix hints, prefix-only requests and tracked assignments, descriptions, MTU and MSS. Physical ports come from the target. | Verify DUID, ISP requirements, port roles and gateway status. | [L910](../index.html#L910) |
| 52 | IPsec (`ipsec`) | Partial | Disabled fixed-peer IKE connections, ESP tunnel selectors, AES proposals, identities, certificate links, optional PSKs, MOBIKE, forced encapsulation, DPD delay and IKEv1 timeout, rekey timers, start, close and dead-peer actions. | Verify activation, routing, lifetimes, NAT, DPD and EAP. | [L2248](../index.html#L2248) |
| 53 | Limiters (`dnshaper`) | Partial | Disabled pipes with fixed rates, packet queue limits, delays, buckets, host masks, scheduler choices, CoDel and FQ-CoDel settings, weighted queues and selected rule links. | Rebuild classifiers and check schedules, dual-family masks, PIE parameters and latency. | [L1226](../index.html#L1226) |
| 54 | NAT (`nat`) | Partial | Disabled IPv4 and IPv6 forwards, port ranges, embedded pass and matching linked pass rules. Outbound address and port translation, subnet 1:1 and IPv6 prefix translation. | Check NAT mode, rule order, reflection and unmatched links. | [L2421](../index.html#L2421) |
| 55 | OpenVPN (`openvpn`) | Partial | Disabled TLS clients and servers with CA, certificate and revocation links, IPv4 and IPv6 networks, routes, redirect, topology, ciphers, digest, keepalive, DNS, NTP and scoped client overrides. Optional TLS keys and passwords. | Review authentication, default overrides, custom directives, key directions and shared-key designs. | [L2054](../index.html#L2054) |
| 56 | Package Manager (`installedpackages`) | Partial | WireGuard tunnels, keys, peers, addresses, MTU, keepalive, optional assignments, routes and validated activation. Optional staged LLDP interfaces and passive protocols, Zabbix agent endpoints and timing, Net-SNMP metadata and IPv4 listeners. | Review WireGuard policy, DNS and default routes. Install plugins first. Rebuild encryption, custom checks, access controls and other packages. | [L576](../index.html#L576) |
| 57 | RRD Data (`rrddata`) | Separate export | Separate per-graph RRDtool XML downloads for supported dumps up to 64 MiB expanded each. | Archive separately from the router restore. | [L2659](../index.html#L2659) |
| 58 | Scheduled Tasks (`cron`) | Partial | Disabled proposals for known bogon, alias and package refresh jobs with simple schedules. | Verify equivalent actions. Custom shell commands are excluded. | [L1453](../index.html#L1453) |
| 59 | Syslog (`syslog`) | Partial | Disabled UDP destinations with IPv4 or IPv6 literals, names, ports, RFC 3164 or RFC 5424 and application filters for supported categories. | Review logging scope, service names, authentication and system categories, binding, facilities and severity levels. | [L1149](../index.html#L1149) |
| 60 | System (`system`) | Partial | Optional identity, timezone, NTP, DNS with mapped gateways, disabled users with expiry dates, groups with remapped IDs and a shorter web session timeout. | Rebuild privileges, passwords, MFA, SSH access, remaining GUI settings and system accounts. | [L516](../index.html#L516) |
| 61 | Static routes (`staticroutes`) | Partial | Disabled IPv4 and IPv6 routes via known matching gateways. | Verify next hops. | [L1193](../index.html#L1193) |
| 62 | System tunables (`sysctl`) | Partial | Optional bounded additions for kern.ipc.somaxconn, net.inet.ip.intr_queue_maxlen and net.inet.tcp sendspace, recvspace, keepidle, keepintvl, keepcnt and msl. | Verify kernel support and defaults first. | [L1441](../index.html#L1441) |
| 63 | SNMP Server (`snmpd`) | Partial | Fill empty contact and location on a disabled os-net-snmp installation. Optional read community if blank. | Reconfigure listeners, access controls, SNMPv3, traps and write permissions. | [L1428](../index.html#L1428) |
| 64 | Traffic Shaper (`shaper`) | Partial | Disabled pipe proposals from absolute ALTQ bandwidth and weighted queues. | Rebuild policies and verify scheduler behavior. | [L1274](../index.html#L1274) |
| 65 | VLANs (`vlans`) | Partial | 802.1Q tags and priorities on mapped parents. Optionally create missing OPT assignments with the source enabled state. | Check trunk and switch settings. | [L755](../index.html#L755) |
| 66 | Wake-on-LAN (`wol`) | Partial | Saved MAC entries on mapped interfaces with os-wol installed. | Check against your target backup and service version. | [L1142](../index.html#L1142) |
| 67 | `gateways` | Partial | Disabled IPv4 and IPv6 next hops, selected monitor parameters, weights, thresholds and failover groups. | Review active status, default routes and policy routing. | [L845](../index.html#L845) |
| 68 | `ca` | Partial | Optional PEM authorities with parent-first issuer resolution. | Verify fingerprints, chains and trust. CA signing keys stay excluded. | [L1957](../index.html#L1957) |
| 69 | `cert` | Partial | Optional base64 PEM certificates and selected private keys. | Verify key pairs and rebind services manually. | [L1957](../index.html#L1957) |
| 70 | `virtualip` | Partial | Optional IP aliases, simple proxy ARP and CARP with VHID, advertisements and password. | Verify failover, peers, ranges, address conflicts and synchronization in isolation. | [L1509](../index.html#L1509) |
| 71 | `bridges` | Partial | Opt-in bridges on assigned OPT ports, STP or RSTP member settings, timers, private and static ports. | Verify filtering and loops, custom port costs, priorities and mirror ports. | [L728](../index.html#L728) |
| 72 | `laggs` | Partial | Mapped spare ports, protocol, failover primary, LACP timeout and supported hash layers. | Verify switch configuration, hardware and assignments. | [L699](../index.html#L699) |
| 73 | `dhcrelay` | Partial | Disabled IPv4 relays with multiple mapped interfaces, a shared server list and agent option. | Check for DHCP service conflicts and CARP dependencies. | [L1546](../index.html#L1546) |
| 74 | `schedules` | Partial | Weekly and month/day time ranges. | Verify timezone, daylight saving, date boundaries and rule associations. | [L2372](../index.html#L2372) |
| 75 | `ifgroups` | Partial | Interface groups with assigned members and references from disabled firewall rules. | Verify group ordering and membership. | [L900](../index.html#L900) |
| 76 | `dhcrelay6` | Partial | Disabled IPv6 relays with multiple interfaces, server lists and relay agent option. | Check competing servers, interface scope and CARP dependencies. | [L1546](../index.html#L1546) |
| 77 | `ppps` | Partial | Optional single-port WAN PPPoE with provider, credentials and selected link settings on a clean DHCP WAN. May dial on restore. | Verify ISP settings and physical assignment. Rebuild multilink, VLAN, reset schedules and advanced PPP settings. | [L787](../index.html#L787) |
| 78 | `crl` | Partial | Optional base64 PEM revocation list snapshot per issuer with OpenVPN references. | Verify signature, issuer, expiry and update process. Rebuild internal issuance and revocation management. | [L1975](../index.html#L1975) |
| 79 | `hasync` | Partial | Optional unicast firewall state synchronization over a dedicated static IPv4 OPT link. Activates on restore. | Verify physical isolation, peer trust, version, firewall rules and failover. Rebuild configuration synchronization separately. | [L1483](../index.html#L1483) |
