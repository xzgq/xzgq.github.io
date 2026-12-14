from html.parser import HTMLParser
import requests as rq

import pandas.io.clipboard as cb


class GeekBench(HTMLParser):
    def __init__(self, processors, mode="v6_cpu", max_pages=50):
        super().__init__()
        self.results = {}
        self.results["summaries"] = (
            "# %-25s     single-core |       multi-cores\n"
            "# %-10sModel%-10s   min  avg  max |   min   avg   max\n"
        ) % (mode, "", "")
        host = "browser.geekbench.com"
        if mode in ["v6_compute", "v6_cpu", "v5_compute", "v5_cpu"]:
            baseurl = f"https://{host}/search?k={mode}&utf8=%E2%9C%93&q="
        else:
            baseurl = f"https://{host}/search?utf8=%E2%9C%93&q="

        for processor in processors:
            cores = power = maxmem = None
            if isinstance(processor, tuple):
                name = processor[0]
                if len(processor) > 1:
                    cores = processor[1]
                if len(processor) > 2:
                    power = processor[2]
                if len(processor) > 3:
                    maxmem = processor[3]
            elif isinstance(processor, str):
                name = processor
            else:
                continue
            if name in self.results:
                self.record(cores, power, maxmem)
                continue
            results = self.results[name] = {}
            self.name = name

            url = baseurl + name.replace(" ", "+")
            ret = rq.get(url, timeout=30)
            if not ret.ok:
                return
            self.found = False
            self.mode = 0
            self.pages = 1
            self.feed(ret.text)
            self.pages = min(self.pages, max_pages)

            self.found = False
            self.mode = 1

            results["index"] = 0
            results["count"] = 0
            results["summary"] = {
                "single": {"min": 0, "max": 0, "avg": 0, "tlt": 0},
                "multi": {"min": 0, "max": 0, "avg": 0, "tlt": 0},
            }

            for page in range(1, self.pages + 1):
                if page > 1:
                    page_url = f"{url}&page={page}"
                    ret = rq.get(page_url, timeout=30)
                    if not ret.ok:
                        return
                self.feed(ret.text)
            self.record(cores, power, maxmem)

        cb.copy(self.results["summaries"])
        print(self.results["summaries"])

    def handle_starttag(self, tag, attrs):
        if self.mode == 0:
            self.handle_starttag_in_get_pages(tag, attrs)
        elif self.mode == 1:
            self.handle_starttag_in_get_results(tag, attrs)
        else:
            print("Encountered a start tag:", tag)

    def handle_endtag(self, tag):
        if self.mode == 0:
            self.handle_endtag_in_get_pages(tag)
        elif self.mode == 1:
            self.handle_endtag_in_get_results(tag)
        else:
            print("Encountered an end tag :", tag)

    def handle_data(self, data):
        if self.mode == 0:
            self.handle_data_in_get_pages(data)
        elif self.mode == 1:
            self.handle_data_in_get_results(data)
        else:
            print("Encountered a data :", data)

    def handle_starttag_in_get_pages(self, tag, attrs):
        if tag != "a":
            return
        self.found = False
        for k, v in attrs:
            if k == "class" and v == "page-link":
                self.found = True
            if k == "href" and v == "#":
                self.found = False
            if k == "rel" and v == "next":
                self.found = False

    def handle_endtag_in_get_pages(self, tag):
        if self.found:
            self.found = False

    def handle_data_in_get_pages(self, data):
        if not self.found:
            return
        pages = int(data.strip())
        self.pages = max(self.pages, pages)

    def handle_starttag_in_get_results(self, tag, attrs):
        if tag != "span":
            return
        self.found = False
        for k, v in attrs:
            if k == "class" and v == "list-col-text-score":
                self.found = True
                break

    def handle_endtag_in_get_results(self, tag):
        if self.found:
            self.found = False

    def handle_data_in_get_results(self, data):
        if not self.found:
            return
        score = int(data.strip())
        results = self.results[self.name]
        if results["index"] % 2 == 0:
            summary = results["summary"]["single"]
            results["count"] += 1
        else:
            summary = results["summary"]["multi"]

        summary["tlt"] += score
        if score > summary["max"] or summary["max"] == 0:
            summary["max"] = score
        if score < summary["min"] or summary["min"] == 0:
            summary["min"] = score
        if results["count"] > 0:
            summary["avg"] = int(summary["tlt"] / results["count"])
        results["index"] += 1

    def record(self, cores, power, maxmem):
        summary = self.results[self.name]["summary"]
        msg = "# %-25s %5d%5d%5d |%6d%6d%6d\n" % (
            f'"{self.name}"',
            summary["single"]["min"],
            summary["single"]["avg"],
            summary["single"]["max"],
            summary["multi"]["min"],
            summary["multi"]["avg"],
            summary["multi"]["max"],
        )

        if maxmem is not None:
            msg += f"# - {cores}, {power}, {maxmem}\n"
        elif power is not None:
            msg += f"# - {cores}, {power}\n"
        elif cores is not None:
            msg += f"# - {cores}\n"

        self.results["summaries"] += msg


# v6_cpu                       single-core        multi-cores
#          Model              min  avg  max     min   avg   max
# "Intel Core i3-N305"        301 1208 1437 |   968  4370  5738
# "Intel Core i9-11950H"     1080 1985 2420 |  4647  8267 11036
# "Intel Core i9-12950HX"    1218 2356 2827 |  6122 12183 15561
# "Intel Core i9-13950HX"    1948 2665 2924 |  9078 14679 19301
# "Intel Core i9-11900KF"    1509 2149 2568 |  5817  9219 11891
# "Intel Core i9-12900KF"    1429 2521 2838 |  9319 13751 17911
# "Intel Core i9-13900KF"    1240 2783 3299 | 11214 18180 22504
# "Intel Core i9-14900KF"    1316 2594 3259 | 12256 17265 22201
# "Intel Core i9-11900K"     1482 2316 2672 |  6880 10580 13699
# "Intel Core i9-12900K"     1747 2572 3097 |  1731 14255 20004
# "Intel Core i9-13900K"     2519 3003 3331 |  8606 19740 24392
# "Intel Core i9-14900K"     1304 3144 3419 | 12888 22521 24336
# "Intel Core i9-12900KS"    1260 2679 3062 |  6305 15311 18699
# "Intel Core i9-13900KS"    2872 3072 3511 | 17445 20215 24751
# "Intel Core i9-14900KS"    2789 3123 3510 | 17820 22348 25980
# "Intel Core i9-11900T"     1510 2007 2427 |  5363  8244 10205
# "Intel Core i9-12900T"      724 2083 2685 |  5062 10502 15339
# "Intel Core i9-13900T"     1322 2589 3017 |  7298 13885 18815
# "Intel Core i9-12900TE"     644 1845 2628 |  4478 10202 12661
# "Intel Core i9-13900TE"    1600 2053 2305 |  6461  9444 15187
# "Intel Core i9-14900TE"       0    0    0 |     0     0     0
# "Intel Core i9-11900"       954 2177 2449 |  5813  8959 11437
# "Intel Core i9-12900"      1008 2355 2724 |  5908 11964 14635
# "Intel Core i9-13900"      1183 2730 3160 |  8821 16496 20614

# "Intel Core i9-14900HX"    1636 2785 3133 |  9169 16106 18978
# "Intel Core i9-14900T"     2945 2982 3019 | 16385 18511 19653
# "Intel Core i9-14900"      1346 1878 3095 |  8957 10834 19411

# "Intel Core i7-1370P"       691 1981 2623 |  1103  8226 12385
# "Intel Core i7-1360P"       984 2172 2550 |  5146  8342 10860

# "Intel Core Ultra 9 185H"  1522 2170 2460 |  9735 12395 14340
# "Intel Core Ultra 7 165H"  1484 2278 2552 |  9725 11851 13642
# "Intel Core Ultra 7 155H"  1251 1988 2385 |  6525 10516 13068

# "AMD Ryzen 9 7940HS"       1109 2409 2790 |  6680 11555 13608
# "AMD Ryzen 9 7940HX"       2334 2707 2796 |  7886 13297 16421
# "AMD Ryzen 9 7945HX"       2413 2868 3023 |  7495 17158 20970
# "AMD Ryzen 9 8945H"        1796 2488 2733 |  6312 10778 13560
# "AMD Ryzen 9 8945HS"       1225 2351 2681 |  5588 11716 13362
# "AMD Ryzen 7 8845H"        1835 2459 2771 |  6998 11735 13317
# "AMD Ryzen 7 8845HS"       1695 2376 2730 |  6823 11701 13541
# "AMD Ryzen 7 8840HS"       1807 2307 2524 |  7297 10095 11738

# v6_cpu                         single-core |       multi-cores
#           Model             min  avg  max |   min   avg   max
# "Intel Core i7-13700HX"     214 2355 2889 |  1728 12550 17773
# - 20C, 8P+12E, 28T, 45W/55W/157W, 192GB
# "Intel Core i9-13900HX"     804 2589 3194 |  2350 15471 21524
# - 24C, 8P+16E, 32T, 45W/55W/157W, 192GB
# "Intel Core i9-13980HX"     473 2688 3234 |  2268 14986 21775
# - 24C, 8P+16E, 32T, 45W/55W/157W, 192GB
#
"""
Intel Core i9 generation 14

Intel Core i9-14900KS    1974 3157 4580 | 12870 23070 29111
 - 24C, 8P+16E, 150W/253W
Intel Core i9-14900K      463 3074 4235 |  1148 20465 30735
 - 24C, 8P+16E, 125W/253W
Intel Core i9-14900KF     433 3061 3608 |  3466 20202 26224
 - 24C, 8P+16E, 125W/253W
Intel Core i9-14900       813 2725 3334 |  8924 16749 21662
 - 24C, 8P+16E, 65W/219W
*************************************************************
Intel Core i9-14900T     1034 2040 2950 |  9149 16061 19975
- 24C, 8P+16E, 35w/105w
Intel Core i9-14900HX     730 2774 3245 |  2013 16381 21524
 - 24 cores, 8P+16E, 45W/55W/157W, 192GB
*************************************************************

Intel Core i9 generation 13

Intel Core i9-13900T     1025 2596 3080 |  7298 14206 18815
 - 24C, 8P+16E, 32T, 35W/106W, 192GB

Intel Core Ultra Processors

*************************************************************
Intel Core Ultra 9 185H   806 2234 2604 |  3016 12119 14759
 - 16C, 6P+8E+2LP, 22T, 35W/45W/115W
*************************************************************
Intel Core Ultra 7 165H   923 2202 2575 |  4713 11205 13985
 - 16C, 6P+8E+2LP, 22T, 20W/28W/115W
Intel Core Ultra 7 165U   828 2111 2437 |  3483  8563 10154
 - 12C, 2P+8E+2LP, 14T, 12W/15W/57W, 96GB
Intel Core Ultra 7 155H   552 2089 2508 |   867 10791 13818
 - 16C, 6P+8E+2LP, 22T, 20W/28W/115W
Intel Core Ultra 5 125H   469 1988 2388 |  1173  9422 12122
 - 14C, 4P+8E+2LP, 18T, 20W/28W/115W

AMD Ryzen 7000

AMD Ryzen 9 7950X        1188 2725 3429 |   606 14921 23717
 - 16C, 32T, 170W/145W
AMD Ryzen 9 7940HX       2533 2687 2792 |  9263 13071 16164
 - 16C, 32T, 55W/75W
*************************************************************
AMD Ryzen 9 7945HX        741 2774 3173 |  4052 16312 21303
 - 16C, 32T, 55W/75W
*************************************************************
AMD Ryzen 9 7945HX3D     2546 2820 2937 | 13163 16483 18367
 - 16C, 32T, 55W/75W

AMD Ryzen 8000
AMD Ryzen 9 8945H        1796 2521 2740 |  6312 11377 13801
 - 8C, 16T, 35w/45w/54w
AMD Ryzen 9 8945HS       1027 2377 2786 |  3765 11697 14038
 - 8C, 16T, 35w/45w/54w
AMD Ryzen 7 8845H        1183 2362 2771 |  5449 11012 13944
 - 8C, 16T, 35w/45w/54w
AMD Ryzen 7 8845HS        301 2405 2825 |  1771 11242 13833
 - 8C, 16T, 35w/45w/54w
AMD Ryzen 7 8840HS       1035 2269 2767 |  5270  9757 11977
 - 8C, 16T, 20w/28w/30w
AMD Ryzen 7 PRO 8840U    1011 2162 2519 |  4138  9394 11083
 - 8C, 16T, 15w/28w/30w

AMD EPYC 9654             672 1865 2149 |  1281 15547 26079
 - 96C, 192T, 320W/360W/400W
"""
#
# Intel Core Ultra Processors
# "Intel Core Ultra 9 185H"   806 2234 2604 |  3016 12119 14759
# - 16C, 6P+8E+2LP, 22T, 35W/45W/115W
# "Intel Core Ultra 7 165H"   923 2202 2575 |  4713 11205 13985
# - 16C, 6P+8E+2LP, 22T, 20W/28W/115W
# "Intel Core Ultra 7 155H"   552 2089 2508 |   867 10791 13818
# - 16C, 6P+8E+2LP, 22T, 20W/28W/115W

"""
# AMD Ryzen 7000
# "AMD Ryzen 9 7950X"        1188 2725 3429 |   606 14921 23717
# - 16C, 32T, 170W/145W
# "AMD Ryzen 9 7940HX"       2533 2687 2792 |  9263 13071 16164
# - 16C, 32T, 55W/75W
# "AMD Ryzen 9 7945HX"        741 2774 3173 |  4052 16312 21303
# - 16C, 32T, 55W/75W
# "AMD Ryzen 9 7945HX3D"     2546 2820 2937 | 13163 16483 18367
# - 16C, 32T, 55W/75W
#
# AMD Ryzen 8000
# "AMD Ryzen 9 8945H"        1796 2521 2740 |  6312 11377 13801
# - 8C, 16T, 35w/45w/54w
# "AMD Ryzen 9 8945HS"       1027 2377 2786 |  3765 11697 14038
# - 8C, 16T, 35w/45w/54w
# "AMD Ryzen 7 8845H"        1183 2362 2771 |  5449 11012 13944
# - 8C, 16T, 35w/45w/54w
# "AMD Ryzen 7 8845HS"        301 2405 2825 |  1771 11242 13833
# - 8C, 16T, 35w/45w/54w
# "AMD Ryzen 7 8840HS"       1035 2269 2767 |  5270  9757 11977
# - 8C, 16T, 20w/28w/30w
# "AMD Ryzen 7 PRO 8840U"    1011 2162 2519 |  4138  9394 11083
# - 8C, 16T, 15w/28w/30w
>>>>>>> 2b3b5700c4588e1ef06ecd9d2eac5e081fc80abc
"""

if __name__ == "__main__":
    # fmt: off
    GeekBench([
        # "Intel Core i3-N100",
        # "Intel Core i3-N200",
        # "Intel Core i3-N305",
        # H/HX
        # "Intel Core i9-11950H",
        # "Intel Core i9-12950HX",
        # ("Intel Core i7-13700HX", "20C, 8P+12E, 28T",
        #  "45W/55W/157W", "192GB"),
        # "Intel Core i9-13950HX",
        # ("Intel Core i9-13980HX", "24C, 8P+16E, 32T",
        #  "45W/55W/157W", "192GB"),
        ("Intel Core i9-13900HX", "24C, 8P+16E, 32T",
         "45W/55W/157W", "192GB"),
        # ("Intel Core i9-14900HX", "24C, 8P+16E, 32T",
        #  "45W/55W/157W", "192GB"),
        # KF
        # "Intel Core i9-11900KF",
        # "Intel Core i9-12900KF",
        # "Intel Core i9-13900KF",
        # ("Intel Core i9-14900KF", "24C, 8P+16E", "125W/253W"),
        # K
        # "Intel Core i9-11900K",
        # "Intel Core i9-12900K",
        # "Intel Core i9-13900K",
        # ("Intel Core i9-14900K", "24C, 8P+16E", "125W/253W"),
        # KS
        # "Intel Core i9-12900KS",
        # "Intel Core i9-13900KS",
        # ("Intel Core i9-14900KS", "24C, 8P+16E", "150W/253W"),
        # T
        # "Intel Core i9-11900T",
        # "Intel Core i9-12900T",
        # ("Intel Core i9-13900T", "24C, 8P+16E, 32T",
        #  "35W/106W", "192GB"),
        # ("Intel Core i9-14900T", "24C, 8P+16E", "35w/105w"),
        # TE
        # "Intel Core i9-12900TE",
        # "Intel Core i9-13900TE",
        # "Intel Core i9-14900TE",
        # Standard
        # "Intel Core i9-11900",
        # "Intel Core i9-12900",
        # "Intel Core i9-13900",
        # ("Intel Core i9-14900", "24C, 8P+16E", "65W/219W"),
        #
        # "Intel Core i7-1370P",
        # "Intel Core i7-1360P",
        # Intel Core Ultra
        # ("Intel Core Ultra 9 185H", "16C, 6P+8E+2LP, 22T",
        #  "35W/45W/115W", "96GB", "Meteor Lake"),
        # ("Intel Core Ultra 7 165H", "16C, 6P+8E+2LP, 22T",
        #  "20W/28W/115W", "96GB", "Meteor Lake"),
        # ("Intel Core Ultra 7 165U", "12C, 2P+8E+2LP, 14T",
        #  "12W/15W/57W", "96GB", "Meteor Lake")
        # ("Intel Core Ultra 7 155H", "16C, 6P+8E+2LP, 22T",
        #  "20W/28W/115W", "96GB", "Meteor Lake"),
        # ("Intel Core Ultra 5 125H", "14C, 4P+8E+2LP, 18T",
        #  "20W/28W/115W", "96GB", "Meteor Lake"),
        # AMD Ryzen 7000
        # ("AMD Ryzen 9 7950X3D", "16C, 32T", "120W/145W"),
        # ("AMD Ryzen 9 7950X", "16C, 32T", "170W/145W"),
        # ("AMD Ryzen 9 7940HS"),
        # ("AMD Ryzen 9 7940HX", "16C, 32T", "55W/75W"),
        # ("AMD Ryzen 9 7945HX", "16C, 32T", "55W/75W"),
        # ("AMD Ryzen 9 7945HX3D", "16C, 32T", "55W/75W"),
        # AMD Ryzen 8000
        # ("AMD Ryzen 9 8945H", "8C, 16T", "35w/45w/54w"),
        # ("AMD Ryzen 9 8945HS", "8C, 16T", "35w/45w/54w"),
        # ("AMD Ryzen 7 8845H", "8C, 16T", "35w/45w/54w"),
        # ("AMD Ryzen 7 8845HS", "8C, 16T", "35w/45w/54w"),
        # ("AMD Ryzen 7 8840HS", "8C, 16T", "20w/28w/30w"),
        # ("AMD Ryzen 7 PRO 8840U", "8C, 16T", "15w/28w/30w"),
        # ("AMD Ryzen AI 9 HX 370", "12C, 24T", "15w/28w/54w")
        # AMD Ryzen 9000
        ("AMD Ryzen 9 9950X", "16C, 32T", "170W"),
        # AMD EPYC 9004
        # ("AMD EPYC 9654", "96C, 192T",
        #  "320W/360W/400W")
    ])
    # fmt: on
