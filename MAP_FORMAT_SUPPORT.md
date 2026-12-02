# Map format support

| Format | Read | Write | Client verified |
| --- | --- | --- | --- |
| ADT v18 | MVER, MTEX, MDDF size, MODF size, MCNK header, MCVT | MHDR points at MCIN and MTEX. MCIN lists all 256 MCNKs. Height is the middle position float. Horizontal position is the 3.3.5 world corner of the chunk. An empty MCSE closes each chunk | No |
| WDT v18 | MPHD global-WMO bit, MAIN flags | MAIN bit 0 for listed tiles | No |
| WDL | MAOF occupancy, first MARE sample | One constant MARE per tile | No |
| DBC WDBC | ChrRaces only at 264 bytes / 66 fields. CharSections only at 40 bytes / 10 fields | Map.dbc, 66 fields, from the AzerothCore MapEntry. AreaTable.dbc, 36 fields, from the 3.3.5.12340 column list. Sound, music, liquid, light and loading-screen ids stay 0 | No |
| SQL | Statements are indexed, not executed | AzerothCore world SQL | No |
| MPQ | Header `MPQ\x1a` | No | No |
| Noggit project | Files kept and typed by extension | No | No |
| Images, text, unknown | Listed, copied, not discarded | No | n/a |

The ADT writer packs a 128-byte MCNK header and raises if that length changes. Sub-chunk offsets are relative to the MCNK magic. MHDR offsets are distances from the first byte of the MHDR data, which is the offset the client uses. MCIN offsets are absolute file positions, and each size includes the 8-byte chunk header, matching the noggit save path. The reader still scans magics, so it can open a tile whose MHDR is empty. Spawn SQL uses the same axes: design (0, 0) is the northwest corner of tile 0,0.

A synthetic terrain grid is a design surface. The ADT exported from it is the same structural writer. `client_playable` stays false until a 12340 client has loaded the files, which has not happened.

VMaps and MMaps are not generated. A client map without them is not a working server map, and the export text says so.
