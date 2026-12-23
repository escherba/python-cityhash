"""
Known-value and interface tests.

These pin the outputs and calling conventions that downstream packages rely
on. A failure here means a change is visible to users: do not update the
expected values without treating it as a breaking change.

Only functions whose values are meant to be stable are pinned: CityHash,
CityHash-CRC, and the FarmHash Fingerprint functions. The other FarmHash
functions may legitimately differ between platforms and builds.
"""
import array
import enum
import os
import sys
import sysconfig
import threading
import unittest

import cityhash
import farmhash

try:
    import cityhashcrc
except ImportError:  # only built for x86-64 with SSE4.2
    cityhashcrc = None


LENGTHS = [0, 1, 3, 4, 8, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 1000, 16383, 16384, 100000]

SEED64 = 0x9AE16A3B2F90404F
SEED64B = 0xC3A5C85C97CB3127
SEED128 = (SEED64 << 64) | SEED64B

SEEDS = {
    "CityHash64WithSeed": (SEED64,),
    "CityHash64WithSeeds": (SEED64, SEED64B),
    "CityHash128WithSeed": (SEED128,),
    "CityHashCrc128WithSeed": (SEED128,),
}


def make_data(n):
    """deterministic test input of length n"""
    return bytes((i * 7 + 3) & 0xFF for i in range(n))


# Values produced by cityhash 0.4.10.
EXPECTED = {
    'CityHash32': [
        3696677242,
        1515932783,
        408630740,
        1241549488,
        3294950173,
        2036829941,
        638687198,
        3906826346,
        2469568013,
        869605477,
        3377299510,
        868202459,
        3255761205,
        3443403997,
        397147989,
        657582291,
        1495293873,
        2444983241,
        2828020151,
        2226032899,
        4040492146,
        2910689710,
        681283099,
    ],
    'CityHash64': [
        11160318154034397263,
        13745158429558087051,
        4662423180930907492,
        17566270577251613586,
        907454142650066470,
        3216519055487487771,
        9140634717936656744,
        14506534093795057959,
        13644964512845808587,
        11907377154618496232,
        974486439631177291,
        4725876071391442332,
        2075876482542579317,
        12463332221145023298,
        9591027090910659807,
        9916392058371417233,
        5845585245908690273,
        9597121884077312597,
        18229932783158529021,
        10711208671167433006,
        16730159743113930447,
        15715672802620105616,
        13378004537081366307,
    ],
    'CityHash64WithSeed': [
        163783069847467613,
        2982131430799095942,
        16901225455471518369,
        1351785329447623657,
        15897632050024416612,
        2313841039762627681,
        3942875043772977457,
        15433479220829296100,
        16822384612096957099,
        8514265264952662678,
        17282159111072212503,
        14647705863370644507,
        12649078087435495314,
        2472889064948268225,
        13995107602703168225,
        3282882668385279010,
        4225698345726798031,
        13988564226931185584,
        15001424627932575106,
        9080458248513567379,
        7019280211951789282,
        13646058685953612045,
        13391393769488231683,
    ],
    'CityHash64WithSeeds': [
        5368305683319664402,
        8899783550580884125,
        11293976204838017169,
        3877646300101205859,
        12849573136297080381,
        7014049447721817436,
        6276206006984637203,
        7927934199446643273,
        14524994512876140746,
        520673961349945894,
        8838249880108599699,
        10144852817101654036,
        2631033140260050535,
        7881917268119199406,
        17635460838181122756,
        12107055575899443343,
        8574194291477274064,
        1316039259066752065,
        16087099305507637963,
        14826171943459184698,
        5340256062281574570,
        11910095541147037351,
        9850209293370698729,
    ],
    'CityHash128': [
        82332263323914296566372529678324145705,
        40006375686323746680486729092445230644,
        194244157890829853324257905705333790259,
        45372594263146258724594416091684347659,
        121113527991786947521254560127970010694,
        333655701852148668408612688873545195981,
        253428645833657501971913948067234360504,
        15737367960576433660609001514179668498,
        35072787112968641937980326176538175163,
        327259189952987593104006482330958852664,
        120154502927351741167047286396782738052,
        271192256605873727491289731760053091663,
        170062688845627840645086753304896811198,
        89384076444289045651668331045196360145,
        158568538246460829676251311597117745737,
        304919369894085021705624086109663648568,
        116756458963040812356443880851411565282,
        196235741088453722308277549551997859145,
        294177482001445911866969630386735722998,
        251592933941941641013075940700982003919,
        190049155695856013326192245557059711864,
        315916721047342638039013129894252172997,
        301839980911666831581970158055960666563,
    ],
    'CityHash128WithSeed': [
        25581586562573117428450875233858180099,
        278151431451770865770021921825754966514,
        152896940721582364980499846874091763309,
        308987086390721046052010559352873231586,
        328961971384713525449232816885554838758,
        242261144293423212902734475252979472008,
        60225758056122313163088341585882354081,
        300502052765961712430459454899417730855,
        30540181927441015849238865816667222252,
        93756420731180983699177145014437426897,
        49342708852541296335319731719620435048,
        57215179657867650813264174125855854768,
        264859642893131282315800687887426076571,
        231402711820759294061209212769282177403,
        84050104489969057349338881115056358175,
        53659328417427665213488262018365133511,
        97685717619891196195555773219251994470,
        277694430489475128609333776621419613843,
        285312881517610803053383873431792334554,
        42498188732074537485114919268964415417,
        226791001985610838476857475461702996175,
        246457201070377724548702698453218965934,
        59219745486362237697861897762659390064,
    ],
    'Fingerprint32': [
        3696677242,
        1515932783,
        408630740,
        1241549488,
        3294950173,
        2808326485,
        3622406732,
        3078644781,
        241354301,
        720690204,
        1977532981,
        137736339,
        4034005250,
        670695759,
        4237239355,
        3320406035,
        1246672741,
        361915595,
        2449764062,
        2466676569,
        2572342305,
        647855299,
        2878726278,
    ],
    'Fingerprint64': [
        11160318154034397263,
        13745158429558087051,
        4662423180930907492,
        17566270577251613586,
        907454142650066470,
        3216519055487487771,
        9140634717936656744,
        14506534093795057959,
        13644964512845808587,
        11907377154618496232,
        14001582926318596329,
        10827710408787052188,
        389040666157116578,
        8638051931306504420,
        14601120872369961854,
        7379187116787024497,
        10961879714037014659,
        10543542710109211584,
        16298571597155337633,
        16150330943325068364,
        3458812956614266748,
        1150524437734664929,
        15548867460290460663,
    ],
    'Fingerprint128': [
        82332263323914296566372529678324145705,
        40006375686323746680486729092445230644,
        194244157890829853324257905705333790259,
        45372594263146258724594416091684347659,
        121113527991786947521254560127970010694,
        333655701852148668408612688873545195981,
        253428645833657501971913948067234360504,
        15737367960576433660609001514179668498,
        35072787112968641937980326176538175163,
        327259189952987593104006482330958852664,
        120154502927351741167047286396782738052,
        271192256605873727491289731760053091663,
        170062688845627840645086753304896811198,
        89384076444289045651668331045196360145,
        158568538246460829676251311597117745737,
        304919369894085021705624086109663648568,
        116756458963040812356443880851411565282,
        196235741088453722308277549551997859145,
        294177482001445911866969630386735722998,
        251592933941941641013075940700982003919,
        190049155695856013326192245557059711864,
        315916721047342638039013129894252172997,
        301839980911666831581970158055960666563,
    ],
}

EXPECTED_CRC = {
    'CityHashCrc128': [
        82332263323914296566372529678324145705,
        40006375686323746680486729092445230644,
        194244157890829853324257905705333790259,
        45372594263146258724594416091684347659,
        121113527991786947521254560127970010694,
        333655701852148668408612688873545195981,
        253428645833657501971913948067234360504,
        15737367960576433660609001514179668498,
        35072787112968641937980326176538175163,
        327259189952987593104006482330958852664,
        120154502927351741167047286396782738052,
        271192256605873727491289731760053091663,
        170062688845627840645086753304896811198,
        89384076444289045651668331045196360145,
        158568538246460829676251311597117745737,
        304919369894085021705624086109663648568,
        116756458963040812356443880851411565282,
        196235741088453722308277549551997859145,
        294177482001445911866969630386735722998,
        146985823121792190292833466297502690097,
        28058768016268927507184172302573545916,
        150064319306586983002603545515648916684,
        332064440369892022432706417062724111472,
    ],
    'CityHashCrc128WithSeed': [
        25581586562573117428450875233858180099,
        278151431451770865770021921825754966514,
        152896940721582364980499846874091763309,
        308987086390721046052010559352873231586,
        328961971384713525449232816885554838758,
        242261144293423212902734475252979472008,
        60225758056122313163088341585882354081,
        300502052765961712430459454899417730855,
        30540181927441015849238865816667222252,
        93756420731180983699177145014437426897,
        49342708852541296335319731719620435048,
        57215179657867650813264174125855854768,
        264859642893131282315800687887426076571,
        231402711820759294061209212769282177403,
        84050104489969057349338881115056358175,
        53659328417427665213488262018365133511,
        97685717619891196195555773219251994470,
        277694430489475128609333776621419613843,
        285312881517610803053383873431792334554,
        331118365798112914113296819577106713741,
        108582051914601794768179258223412791262,
        227882837768155725746445857065157592732,
        325138473444623033990563539215966048516,
    ],
    'CityHashCrc256Bytes': [
        '30f9a5e6242f1695e006ebf1f4bd0868824d627ba6f3b1b30bd84cbd122fa6c9',
        '7a14cf3a7b8de56a510fbef3d57aa988c24104b61c33588adaa30225380100fa',
        '7848482dfbd313c5613138d1f5ded21eb110d60f3dbac72a355b15524ccb7a05',
        'b8939a0e463291c336c984a5fc33d63d6ae764ac5117f8fb09197fe099e758c7',
        '41d6a2d936605f79cda2c6ebc7ebb1a18e82782c9dbd508c702d6119605f1b3a',
        '4ca2812691ae96a95b2f99d71a879be725a3d2a82af0a276f0ef6b329b89126c',
        'ad293b6efdc0e9bd9c846d5ea8c9118f251cc25257ac1e8f0062648d84be1f98',
        '6afa24337c113a27b61f87993b1a770ff21aadbf1ba171dd2a79cf1be49380a8',
        '7c430d6021654e66517d928a97d5fefee7b2803950dbc485686f433548f32194',
        '461e1b95213dec47d507ea01d3b3c6000797d2424973f56c071b36a6f09cb897',
        '98a20cb10bb68e953e813ae5e9e6060b0768b482d94e9895013996e1f381f03a',
        '56785206154b7f51a994e3d66603188f1dad7f41c94dcdcfba7fdff79ed1e9e7',
        '740f52fdb46000c4899b33c6461fc5c0d9f13e9fee1e9ebfb6363a5a76ef0450',
        '7efac438a47336a9404e6c0398f464eea7c99e2ea78f56f405a34e41c48006bb',
        'c4f88b93fafa9d22ede4d5ac4b52ec04115cbbb447e4adcf01c4ac8ff75e8be7',
        '4587dacc666d331088c7339e4e2b27111fe575ab3c206e6e6cfb9de44846d7e9',
        '9d1777820a066b25c3276261993fb26d6f5df48f76e988735ad055adfa0869f1',
        'c4b33316da292d2fa9f874b2c701924607e4cd4c15cd24ae65e9e6af3885c5d1',
        'dcadb7630ddee898ca60473a27fce2b4e23812bee9a1fd09648199bc3ed33d70',
        '76ecf6f00d6d68b9908051fcebd01f97e10a5fb89770946e316bb82b96e7e77f',
        '0a1460c92e3d3efc3d4ea1b2145ab4e7f5a1ec2f12ec1b15bca9c87460b64834',
        '28794fd1775ef33014458f263ec1f6d100c227502c56e570cc9c30a329b78066',
        '63c0214936cc073a47ad2dd9284afe7c679db559f048d1f9700c726564cad323',
    ],
}

def _func(name):
    for module in (cityhash, farmhash, cityhashcrc):
        if module is not None and hasattr(module, name):
            return getattr(module, name)
    raise AssertionError("no such function: " + name)


class TestKnownValues(unittest.TestCase):

    """hash values must not change between releases"""

    def check(self, expected):
        for name, values in expected.items():
            func = _func(name)
            seeds = SEEDS.get(name, ())
            for n, value in zip(LENGTHS, values):
                result = func(make_data(n), *seeds)
                if isinstance(result, bytes):
                    result = result.hex()
                self.assertEqual(result, value, "%s at length %d" % (name, n))

    def test_known_values(self):
        """CityHash and Fingerprint values"""
        self.check(EXPECTED)

    @unittest.skipIf(cityhashcrc is None, "cityhashcrc not built")
    def test_known_values_crc(self):
        """CityHash-CRC values"""
        self.check(EXPECTED_CRC)


CITY_FUNCS = list(cityhash.__all__)
FARM_FUNCS = list(farmhash.__all__)
CRC_FUNCS = list(cityhashcrc.__all__) if cityhashcrc is not None else []
ALL_FUNCS = [_func(name) for name in CITY_FUNCS + FARM_FUNCS + CRC_FUNCS]


class TestInterface(unittest.TestCase):

    """calling conventions that downstream packages rely on"""

    def test_public_names(self):
        """public functions exist and are listed in __all__"""
        self.assertEqual(sorted(CITY_FUNCS), sorted([
            "CityHash32", "CityHash64", "CityHash64WithSeed",
            "CityHash64WithSeeds", "CityHash128", "CityHash128WithSeed",
        ]))
        self.assertEqual(sorted(FARM_FUNCS), sorted([
            "FarmHash32", "FarmHash32WithSeed", "Fingerprint32",
            "FarmHash64", "FarmHash64WithSeed", "FarmHash64WithSeeds",
            "Fingerprint64", "FarmHash128", "FarmHash128WithSeed",
            "Fingerprint128",
        ]))
        if cityhashcrc is not None:
            self.assertEqual(sorted(CRC_FUNCS), sorted([
                "CityHashCrc128", "CityHashCrc128WithSeed", "CityHashCrc256Bytes",
            ]))
        for module, names in ((cityhash, CITY_FUNCS), (farmhash, FARM_FUNCS),
                              (cityhashcrc, CRC_FUNCS)):
            for name in names:
                self.assertTrue(callable(getattr(module, name)), name)

    def test_versions_agree(self):
        """all modules report the same version"""
        versions = {cityhash.__version__, farmhash.__version__}
        if cityhashcrc is not None:
            versions.add(cityhashcrc.__version__)
        self.assertEqual(len(versions), 1, versions)

    def test_input_types_agree(self):
        """str (as UTF-8), bytes, bytearray, memoryview and arrays hash alike"""
        text = u"caf\u00e9 \u2661"  # pylint: disable=redundant-u-string-prefix
        raw = text.encode("utf-8")
        inputs = [text, raw, bytearray(raw), memoryview(raw),
                  array.array("B", raw), type("B", (bytes,), {})(raw)]
        for func in ALL_FUNCS:
            results = [func(arg) for arg in inputs]
            self.assertEqual(len(set(results)), 1, func.__name__)

    def test_return_types(self):
        """integers in range, except CityHashCrc256Bytes which returns bytes"""
        bits = {"32": 32, "64": 64, "128": 128}
        for func in ALL_FUNCS:
            result = func(b"abc")
            if func.__name__ == "CityHashCrc256Bytes":
                self.assertIsInstance(result, bytes)
                self.assertEqual(len(result), 32)
                continue
            self.assertIsInstance(result, int)
            width = [b for k, b in bits.items() if k in func.__name__][0]
            self.assertTrue(0 <= result < 2 ** width, func.__name__)

    def test_keyword_arguments(self):
        """data and seeds may be passed by keyword"""
        self.assertEqual(cityhash.CityHash64(data=b"abc"), cityhash.CityHash64(b"abc"))
        self.assertEqual(
            cityhash.CityHash64WithSeed(data=b"abc", seed=5),
            cityhash.CityHash64WithSeed(b"abc", 5))
        self.assertEqual(
            cityhash.CityHash64WithSeeds(b"abc", seed0=5, seed1=6),
            cityhash.CityHash64WithSeeds(b"abc", 5, 6))
        self.assertEqual(
            cityhash.CityHash128WithSeed(b"abc", seed=5),
            cityhash.CityHash128WithSeed(b"abc", 5))
        self.assertEqual(
            farmhash.FarmHash32WithSeed(b"abc", seed=5),
            farmhash.FarmHash32WithSeed(b"abc", 5))
        self.assertEqual(
            farmhash.FarmHash64WithSeeds(b"abc", seed0=5, seed1=6),
            farmhash.FarmHash64WithSeeds(b"abc", 5, 6))

    def test_default_seeds_are_zero(self):
        """omitted seeds default to 0"""
        for name in ["CityHash64WithSeed", "CityHash64WithSeeds",
                     "CityHash128WithSeed", "FarmHash32WithSeed",
                     "FarmHash64WithSeed", "FarmHash64WithSeeds",
                     "FarmHash128WithSeed", "CityHashCrc128WithSeed"]:
            if name.startswith("CityHashCrc") and cityhashcrc is None:
                continue
            func = _func(name)
            nargs = 2 if name.endswith("Seeds") else 1
            self.assertEqual(func(b"abc"), func(b"abc", *([0] * nargs)), name)

    def test_bad_data_type(self):
        """TypeError for unsupported data types"""
        for func in ALL_FUNCS:
            for bad in (None, 1, 1.0, [], object()):
                with self.assertRaises(TypeError):
                    func(bad)

    def test_non_contiguous_buffer(self):
        """BufferError for non-contiguous buffers"""
        strided = memoryview(b"abcdef")[::2]
        for func in ALL_FUNCS:
            with self.assertRaises(BufferError):
                func(strided)

    def test_unencodable_string(self):
        """UnicodeEncodeError for strings that are not valid UTF-8"""
        for func in ALL_FUNCS:
            with self.assertRaises(UnicodeEncodeError):
                func(u"\ud800")  # pylint: disable=redundant-u-string-prefix

    def test_seed_out_of_range(self):
        """OverflowError for seeds that are negative or too large"""
        cases = [
            (cityhash.CityHash64WithSeed, 64),
            (farmhash.FarmHash32WithSeed, 32),
            (farmhash.FarmHash64WithSeed, 64),
            (cityhash.CityHash128WithSeed, 128),
            (farmhash.FarmHash128WithSeed, 128),
        ]
        for func, width in cases:
            func(b"abc", 2 ** width - 1)
            for bad in (-1, 2 ** width):
                with self.assertRaises(OverflowError):
                    func(b"abc", bad)

    def test_float_seeds(self):
        """
        Legacy behavior: 32- and 64-bit seeds truncate floats, 128-bit seeds
        reject them. Kept for compatibility.
        """
        self.assertEqual(
            cityhash.CityHash64WithSeed(b"abc", 1.9),
            cityhash.CityHash64WithSeed(b"abc", 1))
        self.assertEqual(
            farmhash.FarmHash32WithSeed(b"abc", 1.9),
            farmhash.FarmHash32WithSeed(b"abc", 1))
        with self.assertRaises(TypeError):
            cityhash.CityHash128WithSeed(b"abc", 1.0)


    def test_seed_types(self):
        """
        Which seed types are accepted (as of 0.4.10): 128-bit seeds take
        exactly int; 32- and 64-bit seeds take anything convertible to int.
        """

        class IntSubclass(int):
            """int subclass"""

        class Color(enum.IntEnum):
            """IntEnum"""
            RED = 5

        int_likes = [True, IntSubclass(5), Color.RED, 1.0]
        try:
            import numpy  # pylint: disable=import-outside-toplevel
            int_likes += [numpy.int64(5), numpy.uint64(5)]
        except ImportError:
            pass

        seed128 = [cityhash.CityHash128WithSeed, farmhash.FarmHash128WithSeed]
        if cityhashcrc is not None:
            seed128.append(cityhashcrc.CityHashCrc128WithSeed)
        for func in seed128:
            for seed in int_likes + [None, "5", 5j]:
                with self.assertRaises(TypeError, msg=(func.__name__, seed)):
                    func(b"abc", seed)

        seed_small = [cityhash.CityHash64WithSeed, cityhash.CityHash64WithSeeds,
                      farmhash.FarmHash32WithSeed, farmhash.FarmHash64WithSeed,
                      farmhash.FarmHash64WithSeeds]
        for func in seed_small:
            for seed in int_likes:
                self.assertEqual(func(b"abc", seed), func(b"abc", int(seed)),
                                 (func.__name__, seed))
            for seed in (None, "5", 5j):
                with self.assertRaises(TypeError, msg=(func.__name__, seed)):
                    func(b"abc", seed)


class TestThreads(unittest.TestCase):

    """concurrent calls give the same results as sequential ones"""

    def test_concurrent_hashing(self):
        """hash small and large inputs from several threads at once"""
        inputs = [make_data(n) for n in (3, 1000, 16384, 100000)]
        inputs += [bytearray(inputs[-1]), memoryview(inputs[-1]),
                   inputs[-1].decode("latin-1")]
        expected = [[func(x) for x in inputs] for func in ALL_FUNCS]
        errors = []
        barrier = threading.Barrier(8)

        def worker():
            try:
                barrier.wait()
                for _ in range(20):
                    for func, values in zip(ALL_FUNCS, expected):
                        for x, value in zip(inputs, values):
                            if func(x) != value:
                                errors.append((func.__name__, len(x)))
            except Exception as exc:  # pylint: disable=broad-except
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])

    @unittest.skipUnless(sysconfig.get_config_var("Py_GIL_DISABLED"),
                         "not a free-threaded Python build")
    def test_gil_stays_disabled(self):
        """importing the modules does not re-enable the GIL"""
        if "PYTHON_GIL" in os.environ or "gil" in sys._xoptions:
            self.skipTest("GIL setting overridden")
        self.assertFalse(sys._is_gil_enabled())  # pylint: disable=protected-access


if __name__ == "__main__":
    unittest.main()
