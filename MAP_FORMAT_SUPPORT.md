# Map format support

| Format | Read | Write | Client verified |
| --- | --- | --- | --- |
| ADT v18 | MVER, MTEX, MDDF size, MODF size, MCNK header, MCVT | One texture layer, flat relative MCVT, height in the MCNK header | No |
| WDT v18 | MPHD global-WMO bit, MAIN flags | MAIN bit 0 for listed tiles | No |
| WDL | MAOF occupancy, first MARE sample | One constant MARE per tile | No |
| DBC WDBC | ChrRaces only at 264 bytes / 66 fields. CharSections only at 40 bytes / 10 fields | No | No |
| SQL | Statements are indexed, not executed | AzerothCore world SQL | No |
| MPQ | Header `MPQ\x1a` | No | No |
| Noggit project | Files kept and typed by extension | No | No |
| Images, text, unknown | Listed, copied, not discarded | No | n/a |

The ADT writer packs a 128-byte MCNK header and raises if that length changes. Offsets are relative to the MCNK magic. MHDR offsets are distances from the MHDR data, which is one of the public conventions. The reader scans magics and does not depend on MHDR.

A synthetic terrain grid is a design surface. The ADT exported from it is the same structural writer. `client_playable` stays false until a 12340 client has loaded the files, which has not happened.

VMaps and MMaps are not generated. A client map without them is not a working server map, and the export text says so.
