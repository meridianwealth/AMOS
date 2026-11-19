"""Every scenario builder, hashed — the surface nothing was watching.

**The finding this closes.** 4,314 lines of builder across two harnesses, with
exactly one content assertion anywhere against them (a single `getsource`
substring check on `f3_4`), while the ORACLES they feed are byte-pinned to a
reference pack. The thing being tested was protected and the thing constructing
the test was not. A builder change can move a verdict without touching an
oracle, which is how F3-4's builder change hid inside a build.

**How a change is made.** Re-pin here, in the SAME commit as a `ScenarioChange`
entry naming the symbol — either a §46.3 repair with its verdict predicted, or
`kind=HARNESS_CHANGE_OUTSIDE_REPAIR` with an uncapped reason that is not
second-guessed. `scenario_changes.check_pending()` raises at import otherwise.
Re-pinning alone does not satisfy it: the entry is what the drift is checked
against.

**Two builders are deliberately NOT pinned**, and this is a hole with a name
rather than an omission: A1-2 and A1-3 are `lambda` expressions inside the
`_BESPOKE` literal, so they have no symbol to hash. Both belong to DEMOTED
scenarios that are never built — `classify` declines them before any builder
runs — so the unpinned surface is code that does not execute. If either is ever
undemoted, give it a named function first.

Generated 2026-08-12 from `apex_harness.BUILDERS` and `apex_harness_m11._BESPOKE`.
"""

from __future__ import annotations

#: `"module:function"` -> sha256 of the function's AST source segment.
BUILDER_PIN = {
    "apex_harness:e1_1":                         "1f6d4e9389071e84e41878e72a123cfee71a5088f7e8aecd8a9f1f8f8412976d",
    "apex_harness:e1_2":                         "92fbc7b8db7553b26829a27a64a7e5a771e41465168be716d51d14c88ca5bb5b",
    # RE-PINNED 2026-08-19, declared as `2026-08-19-e1-3-explicit-alpha`
    # (§46.3 case (c)). Was
    # `f68154c5862504e1c0a0da9e435aaa9ad25a885c5e6c8d22ef97b1734a4b8d21`.
    # The builder now passes `alpha_model=TrendBreakoutForecastModel()`
    # explicitly instead of inheriting `strategy.active`. Verdict unchanged,
    # (True, None) before and after — §46.3 forces that and it holds.
    "apex_harness:e1_3":                         "37af4e8f5854a33ffa0da68e258e260115ffa9410224161a62233f5b2b6ac344",
    "apex_harness:e1_4":                         "96216d3de6b4e23c7dd803aa93b1ded69729ca4b57c1e2cc84b88e6ca19590a1",
    "apex_harness:e2_1":                         "c520fc0bc1e931313c919db1caf9ec9b45d36fa0f920c98ee42b0bd10ae7cb53",
    "apex_harness:e2_2":                         "0cc40d94faf066418008fb92f4818aa5729a97cf3451529d0172f842af8f91f8",
    "apex_harness:e2_3":                         "f554c87a2aad87b32be7b7af18f8b98df94f5bdfd9d5fe4aeac4cce592f4d193",
    # RE-PINNED 2026-11-19, declared as `2026-11-19-e2-4-reads-the-record`
    # (F72 / CL-798, outside repair). Was
    # `e843667b76e91ffd68bda5edd0e0588ea2e7fcbbe5e5b11196b71c58a7d4584f`.
    "apex_harness:e2_4":                         "2f2d35b7631461f74a81be54261b201497235d782d78db517df296cd62905b39",
    "apex_harness:e3_1":                         "b13d0e1ff66b970a701340414b7fb5da44c329c83c62607ed92a040895ed6b1c",
    "apex_harness:e3_2":                         "723fe93b691eb55183b4305a5e0d69d0980f4c62bc88dbebcea5e04a20c89b95",
    "apex_harness:e3_3":                         "ac6cc3a438d081f90d1cffe6c55d579b76a65bac8031b745828dcb26013ffeff",
    "apex_harness:e3_4":                         "191687a518659800b163d04d8120e9f31af84b01c3332b04cad0b61b595ff034",
    "apex_harness:f1_1":                         "632cb9244f28b9b9734811990fdef5eb8413ce7b2eadffc51c76c611fe8a2197",
    "apex_harness:f1_2":                         "7ae49911ec2998674d20d9247d0488921a75bd59fe99e12dd29d9edf17f80528",
    "apex_harness:f1_3":                         "cc464c115721b10682aab958be05de63ab864a8b42ac2dd7ed05fd767cbb8385",
    "apex_harness:f1_4":                         "930c30c5e3e10d17d1357a2870b5096832e478da95d1e64144f6894dc83361ac",
    "apex_harness:f2_1":                         "0c9133a9f45e8b3086cda4fbc9aadf5df33fb4a23e3b342933c6bcbbdccf8238",
    "apex_harness:f2_2":                         "5da4c415255cc2ce9626afbb5a28602993f98300e6f4eb26ed6d53a290c66d19",
    "apex_harness:f2_3":                         "06313314a71bff2cc4dfa05a54d67ae0678f7baeef6b90df8094fd88211a3680",
    "apex_harness:f2_4":                         "bd77283c139705ed97bdedb6f77380831a543cab79c27b9c01b0a03968559659",
    "apex_harness:f3_1":                         "d2db5d1f3ac9bfc771b4431848001d0afaeb1fc200af94016e7b8881d65616aa",
    "apex_harness:f3_2":                         "ff60f0346a1aac79a9e63867c0dba70b3cf8a40d67fbf9c64af67e4e2449576f",
    "apex_harness:f3_3":                         "4cb0b4556bd7cc8632d18cdb7f698dd1773f8e722d32c0064fdc994206e28ddb",
    "apex_harness:f3_4":                         "f5eadf58327a91ef168e3c6980a161e75d9ad7b41eccb9b9536c9dbaa9b621d4",
    "apex_harness:f4_1":                         "d6247833d0f273de0a337070bffb3b1b6d960c7eabd0da503330f29ba1676323",
    "apex_harness:f4_2":                         "f4282bf698b4030a98bd70d2842894db6a2128448df77508176d2819a64bd43b",
    "apex_harness:f4_3":                         "738025662a7d9a134fdd263a999349814d75cc83616d45ee26d4938bb60aa964",
    "apex_harness:f4_4":                         "66708e133c5ac0c94342b3a5de80d9d6763ea684f769fd6328a8a6850f0ec233",
    "apex_harness:f5_1":                         "87ba127f35426f7698dfc30e749017fb388332472b88507f2419c9e5e39beb23",
    "apex_harness:f5_2":                         "78d6f3477c7aa1059d01a11fce11b8c630259d3942c8803b11e87a2c510cc1ac",
    "apex_harness:f5_3":                         "b78bc81cb6da19592ff8bf314d6cb9d2bcef9103910e804e3a54ede2fd7f2aec",
    "apex_harness:f5_4":                         "8b9d74e7a5a399358334514e54b5ab61f797d3a66740f1a4f91518c3f77bc4cd",
    "apex_harness:f6_1":                         "d709ddff2bb5e8a6503bd2e13f393ec605a3482f015fe6a9aa93d156a00d583c",
    "apex_harness:f6_2":                         "9e02e5502674dd3dacf85fbbbc1bc6dfffc38e7a8589d8f20e07e7b93d0599dc",
    "apex_harness:f6_3":                         "4046f2d0a42b853f88df1ce55302422aa9c6810e53184ef32f30938786327cd1",
    "apex_harness:f6_4":                         "7d6af5b3f4b66f48080a192e38e61226275436006e2c8e72928242f0be50cc5d",
    "apex_harness:f7_1":                         "5ef0ccef4a2352e5ae9deaa3c35b00f80f19ddf7cd2f8e066ed9dd9c7c989058",
    "apex_harness:f7_2":                         "81af48e734ad18d5a3e2cdee5d721dc8fc97a8ee94473760d88411da127c72b9",
    "apex_harness:f7_3":                         "846d1e99a0f4249488827006fdf6d2134b44bc0543e1db08146210c8c52a15ab",
    "apex_harness:f7_4":                         "818ac7d6cc4c82b90caf3798fd85328dda8efc3aaa7b8aaef3ce779910bc6bd0",
    "apex_harness_m11:_a1_1":                    "6eb6787814879f8d1f60db199eebcd2790ad681025cdcd7a5448e78365bf46cf",
    "apex_harness_m11:_a1_4":                    "21e6a6738e4d5721dcf680cad6fc172c5d06fe5f11e23f2fba36f9d0f6e581e4",
    "apex_harness_m11:_a2_1":                    "634f64c9047003904da15a815f63491a04048880be02df7e8f1d03b3a9e39271",
    "apex_harness_m11:_a2_2":                    "1951b425af4c94ae4ca5b7c33bc255e65f23d5405a3cf52e4418b41fab182a89",
    "apex_harness_m11:_a2_3":                    "25df8623a3259e9ff1816aacc1608bbc315bc18880d4ab8a031f4dfce2e92585",
    "apex_harness_m11:_a2_4":                    "31b79de38d9cb6dfeffa9238114c50691583905f2853b0b9d4301d6db4d00b8a",
    "apex_harness_m11:_a4_1":                    "4d8cb97b46886fd58192407499592b6f08bbe7412722d2d53a87fa7cc51bdeb6",
    "apex_harness_m11:_a4_3":                    "910cb3b18790599f526483e1c42bcf19c8e6193ae20eb6cc2fe18054729ff73e",
    "apex_harness_m11:_a4_4":                    "e61d1c1c6548dba8de5783af3e75122d13a11ed44be4cb826a0a33853aea2f27",
    "apex_harness_m11:_a5_1":                    "c0b58fd11a978d6bb691b89e09e56e7618ab26efc618996260f45f2a75e6dbb5",
    "apex_harness_m11:_a5_2":                    "2844dc8a955ba9b6d22c24cf8ac24943f426f6d02b54f002b0614ad3681dc525",
    "apex_harness_m11:_a5_4":                    "b5f87d7c651e87681dbfa162e9a88784b5fa60478f0fd22c4f71583c9c75527b",
    "apex_harness_m11:_a6_1":                    "318985644fea2255d6511c6392036a9d9469360c865dfd841f5f96e4d44fcb9e",
    "apex_harness_m11:_a6_2":                    "ed5f11b4b106f41140f7f12054a68993d0471341436fe6d5a61d50bb4ebd1175",
    "apex_harness_m11:_a6_3":                    "2d864283807b8860f1ee5f774d92a1b2ac2c3b4d1ec2908f68e52781a7e6e38c",
    "apex_harness_m11:_a6_4":                    "34826ce65e4b165b159c412e4a51720e7e6ca85a05174e7998e7f552994fd3ed",
    "apex_harness_m11:_b3_2":                    "a0f47c611611b2b37b44cdf90aec5f77a8f3e01704032f6886d99c05c7262c46",
    "apex_harness_m11:_b3_3":                    "0db8a7795d601a943fe70cf332e7264952ad212efba489165d416b60835b7a10",
    "apex_harness_m11:_b3_4":                    "2c68a59ac2cc8a11bd5b54107a8ea346e2fb70b5d8a0732a8ca243cf372f9bba",
    "apex_harness_m11:_d2_1":                    "4597b6fff46d89a585a7b830d1dd3189dc2b3d0f7fe4757dab3933421d0a0b1c",
    "apex_harness_m11:_d2_3":                    "e7e7227a3ca6e72468abbfb4de9d7fb8feafa945666c04f031c5968e3e81ae53",
    "apex_harness_m11:_d5_2_change":             "0a792159e0c1d1f348b76e4567da653ee40f7ef0df9ada655e9c0a9aaa121e75",
    "apex_harness_m11:_g1_1":                    "f672f597f62e64b280f75661e84d448c6447f22a584565d08ccb82c933d61ff3",
    "apex_harness_m11:_g1_2":                    "c7817e547cfb8d7343e38ff78a6c1bf73e01e7a734a77935eb17b41812500cad",
    "apex_harness_m11:_g1_3":                    "d2dbede7d7ebd9a04348200d3d14212e9b3b37872edee198d4f965297b1914bb",
    "apex_harness_m11:_g1_4":                    "be833e3f019e4324a3737989c42b8c57813fb195cbd26477f16ed750f3cb3eea",
    "apex_harness_m11:_g2_1":                    "ee22f3092c5468310e7c33f57097e089190273443d1c7dfa2678c54df0de7096",
    "apex_harness_m11:_g2_2":                    "b465964a11fbd871d0094c4327bb4d8a2b85c8b49c4dc1828b13dde4ea70912c",
    "apex_harness_m11:_g2_3":                    "291faccfbeedab17600481a42b3544b780d8c56cf32704c97bc12d5f84b04cbc",
    "apex_harness_m11:_g2_4":                    "74c9aa9e4799fcb29d3d8fd5baf40ea342e1713a6df0a0149a763e2e5aec9d08",
    # Family C6, added 2026-08-13 with capital state and the pause ledger.
    # C6-4 has no builder: ruled not built, blocked on a registered
    # cross-class universe and multi-horizon evaluation.
    # Helpers `_c6_pipeline` and `_c6_events` are unpinned, same hole.
    "apex_harness_m11:_c6_1":                    "928079ff1021436a15368d06fed2a2572f0fca57f60c65f55e2d4f8680c70d53",
    "apex_harness_m11:_c6_2":                    "f14ff94bd8e2f2cdeffb461a021748ca6d0e2b8e0da5e9ea5a2418a606a20b29",
    "apex_harness_m11:_c6_3":                    "77dbcb861c895a5bebe064f43e834ca83bfd3ebc3a4f616fadfa024499288f47",
    # Family B4, added 2026-08-13 with the backfill ledger. Helpers
    # `_b4_setup`, `_b4_eval` and `_b4_offer` are unpinned, same hole.
    "apex_harness_m11:_b4_1":                    "2753227be95902c911282fb76528ac329e72c108e97b83a12f12b9884d54ec86",
    "apex_harness_m11:_b4_2":                    "5ee996e88c017b9dce7c937ebc7cf37f641d37261de7578646a7d3b793d47de8",
    "apex_harness_m11:_b4_3":                    "54762544ec14b6917d48ead8dd7bd4a139d10ae7d24a37936a270f1fed3294cc",
    "apex_harness_m11:_b4_4":                    "32c63542ac151be4243cebdc4e79df24636668e1955c4b65ac7a1cc99d1fd4ee",
    # Family A3, added 2026-08-13 with the candidate-value ledger.
    # Helpers `_a3_ledger` and `_a3_eval` are unpinned, same hole as the
    # B1 and G3 notes below; `_a3_eval` is the sharper one, since it is
    # what maps Apex's own events onto the record.
    "apex_harness_m11:_a3_1":                    "a7f012bd8f0af0f24024a9102b43367b3593de3c4cfa32712cc8275187d27887",
    "apex_harness_m11:_a3_2":                    "d91b757cb4662421cf60e738c773d08d47650f96a7123b62a91a6b8dfc3645a2",
    "apex_harness_m11:_a3_3":                    "b3c5b26728784f01cb8ca0838e0a8dab5d9284b7b3557affaa970c879ebba97f",
    "apex_harness_m11:_a3_4":                    "191fc7e0b60aea5bd03c6efc458dc197b54026e2a1ca745fc87d917a2a8cf1a5",
    # Family B1, added 2026-08-13 with the ambiguity-ledger build.
    #
    # Their two helpers are NOT pinned — `_b1_pipeline` and
    # `_b1_unknown_state` — the same hole the G3 note below names, and named
    # again rather than assumed carried over. `_b1_unknown_state` is the more
    # interesting of the two: it exists so no builder spells "UNKNOWN" itself,
    # and a change to it would move what all four construct without drifting
    # any hash here.
    "apex_harness_m11:_b1_1":                    "e895467b9dbb0a41a26455ba1dd60271306759ef5bff42eec3c33ce8ffd55a8b",
    "apex_harness_m11:_b1_2":                    "a81a6ede7d4b8591b793983f5bd4253c73b34cc1aff8b89288ea77538c554bd3",
    "apex_harness_m11:_b1_3":                    "50c66b26bdedff3632e8b090704531753f21c846a9d218b0d706f11fbc964887",
    "apex_harness_m11:_b1_4":                    "d2beab7eee921d8130779480d0e537db954c652005bf2d38020e50d991ccc635",
    # Family G3, added 2026-08-13 with the configuration-identity build.
    #
    # **Their five helpers are NOT pinned** — `_g3_config`, `_g3_version`,
    # `_conflicts_of`, `_versions_seen`, `_rollback_seen`. That is the same
    # hole `_pipeline_eval` sits in and it is named here rather than left to
    # be found: this table is generated from the BUILDER registries, so a
    # function a builder calls is outside its scope by construction, and a
    # change to one of those five would move what these four scenarios
    # construct without drifting any hash. Widening the pin to helpers is a
    # change to a control and belongs to whoever owns the control.
    "apex_harness_m11:_g3_1":                    "c69f38d250ec80ec40aab3bfc11ce6f483097bd19bb72ec2aff5eb245b55b75e",
    "apex_harness_m11:_g3_2":                    "722b4e03cd3ce5b3b2134895c3432dd4f884c22443f44f2be54205836e9fb961",
    "apex_harness_m11:_g3_3":                    "29d25bbe9532cc18586066ed7bc5cdc01edc9b2db8115fde6e25d95fbd84b2d4",
    "apex_harness_m11:_g3_4":                    "2ad9691f04248de7940623e762ac4e3617c185593f4d550a496e8e717f0dd6cd",
    "apex_harness_m11:_h2_1":                    "0f87a3163fe7999fb8a22091b2b812a247cee8a9b93a9560c24b2be233f5e68d",
    "apex_harness_m11:_h2_2":                    "c0355ec24c8b03e5802bb411405c9868ba70657b53dac2dc0f6eefdc906783dd",
    "apex_harness_m11:_h2_3":                    "9769a150fc30c6643808bde412053d60e1ba80f6ed528f976af8bfeb8747849b",
    "apex_harness_m11:_h2_4":                    "cae1562fa4301f299984fa936939b81b36b451b423307dcc10f5ac9c45204d83",
    "apex_harness_m11:_j1_2":                    "9e833dfe9f1bfb5b41d4c651e3adff078a0bfc43fb80322314c680444d80eba5",
    "apex_harness_m11:_j1_3":                    "c07c2b64f1cf213cdda20f1c86ae7c18663e189e20a431447f207e0b029a3fcb",
    "apex_harness_m11:_j1_4":                    "3956e6502b4966708cc2079006b29214cb6452ed76c943974c042d1bff1508cd",
    "apex_harness_m11:_j3_3":                    "7484b81ea8f5c7f554577de81265963729b822417e45835f55687bcee958b0b7",
}
