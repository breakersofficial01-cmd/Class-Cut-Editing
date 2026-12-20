#!/usr/bin/env python3
"""Turn the clip drafts below into clips.py specs, timed from forced-aligned words.

usage: python3 build_specs.py <words_dir> <specs_out_dir> [clip numbers...]
words_dir holds NN.json from engine/falign2.py ([[start, end, word, cue, prob], ...] in raw-clip seconds).

Each draft names words, not seconds: "start"/"end" are words where the clip begins/ends, and every beat has
"find": the first spoken word(s) of the caption. Times are looked up in the aligned words, so a caption appears
exactly when the teacher says it. Text in "lines" is the owner's transcript wording.
"""
import json, os, re, sys

PUN = r"[।,?!\"'‘’“”—\-:;()]+"
clean = lambda x: re.sub(r"\s+", " ", re.sub(PUN, " ", x)).strip()

# frame layouts (see the contact sheet): where captions, stickers and the zoom centre go
# The teacher walks across the whole frame (board, PDF and 3D views change inside a clip), so every clip uses
# centred lower-third captions and an upper-right sticker spot (checked on 5 frames per clip).
_C = dict(look={"x": 0.5, "y": 0.9}, sticker=[1740, 330], zc=[0.5, 0.45])
LAY = {"pdf_left": _C, "pdf_right": _C, "board": _C, "board_r": _C}

D = {}
D["01"] = dict(slug="promo-masterclass", src="raw/01.mp4", style="F", lay="board", hook=32,
    start="একটা ক্লাসের", end="শেষ করে ফেলবো",
    beats=[dict(find="একটা ক্লাসের", lines=[[["একটা ক্লাসেই", "w"], ["১০০% বেসিক", "key"]]], sticker="💯"),
           dict(find="প্লাস অ্যাডভান্সড", lines=[[["অ্যাডভান্সড টপিকও", "alt"], ["ক্লিয়ার", "key"]]]),
           dict(find="CQ সাজেশন MCQ", lines=[[["CQ", "key"], ["MCQ", "alt"], ["SQ", "key"], ["সাজেশন", "w"]]], sticker="📝"),
           dict(find="ইন ডেপথ", lines=[[["আলাদা করে", "w"], ["ইন-ডেপথ", "key"]]]),
           dict(find="সেই ক্লাসটাকে", lines=[[["সেই ক্লাসটাকে", "w"], ["কি বলবা?", "key"]]], sticker="🤔", hold=2.2)],
    headlines=[dict(find="ওয়েলকাম", dur=3.4, text="BIOLOGY MASTERCLASS", sub="জীবের প্রজনন", y=300, size=130)],
    leaks=[3], sfx=[["riser", "সেই ক্লাসটাকে", -1.2, 0.5]])
D["03"] = dict(slug="english-term-trap", src="raw/03.mp4", style="C", lay="pdf_left", hook=38,
    start="এখানে ইংলিশ নামটা", end="পইড়ো",
    beats=[dict(find="ইংলিশ নামটা", lines=[[["ইংলিশ নামটা", "key"]], [["খেয়াল করো!", "w"]]], sticker="👀"),
           dict(find="সহবাসীর", lines=[[["সহবাসী • ভিন্নবাসী", "alt"]], [["দুইটারই ইংলিশ নাম", "w"]]]),
           dict(find="প্যাঁচ", lines=[[["টিচার", "w"]], [["প্যাঁচ", "neg"], ["লাগাবে", "w"]]], sticker="😈"),
           dict(find="ইংলিশ টার্ম", lines=[[["পরিচিত টার্মের", "w"]], [["ইংলিশ নাম", "key"]]]),
           dict(find="বাংলা ভার্সনের", lines=[[["বাংলা ভার্সন", "w"]], [["এভয়েড করে", "neg"]]], hold=2.4)],
    leaks=[2], pulse_neg=True)
D["04"] = dict(slug="boi-hoitese-bap", src="raw/04.mp4", style="D", lay="board", hook=40,
    start="এখানে একটা জিনিস", end="মেনে চলতে হবে বুঝছো",
    beats=[dict(find="এখানে একটা জিনিস", lines=[[["একটা জিনিস", "w"], ["বলে রাখি", "key"]]]),
           dict(find="ক্যাচাল", lines=[[["পরে", "w"], ["ক্যাচাল", "key"], ["লাগবে!", "w"]]], sticker="⚠️"),
           dict(find="চারটা স্তবক", lines=[[["ইন্টারে", "w"], ["৪টা", "neg"], ["স্তবক?", "w"]]]),
           dict(find="আমাদের বইয়ে", lines=[[["আমাদের বইয়ে", "w"], ["৫টা", "key"]]]),
           dict(find="পাকনা", lines=[[["পাকনা", "key"], ["বান্দা", "w"]]], sticker="🤓"),
           dict(find="ফ্লেক্স", lines=[[["ফ্লেক্স", "alt"], ["নেয়", "w"]]]),
           dict(find="বই হইতেছে বাপ", lines=[[["বই", "w"], ["হইতেছে", "w"], ["বাপ!", "key"]]], sticker="📖"),
           dict(find="অমান্য", lines=[[["বাপের কথা", "w"], ["অমান্য", "neg"], ["করা যায় না", "w"]]], hold=2.2)],
    leaks=[3, 5], pulse_neg=True)
D["05"] = dict(slug="label-one-side", src="raw/05.mp4", style="E", lay="board", hook=36,
    start="এখন ফুলের গঠনটা", end="একদিকে করবা বুঝছো",
    beats=[dict(find="ফুলের গঠনটা আমরা", lines=[[["ফুলের গঠন", "key"]], [["আঁকতে পারলে?", "w"]]], sticker="✍️"),
           dict(find="মার্ক চলে আসবে", lines=[[["সোজা", "w"]], [["৩ মার্ক", "key"]]]),
           dict(find="কমন মিসটেক", lines=[[["কমন", "w"]], [["মিসটেক", "neg"]]], sticker="❌"),
           dict(find="কিসের চিত্র", lines=[[["চিত্রের", "w"]], [["নাম লিখবা", "key"]]]),
           dict(find="মার্কিং করবা", lines=[[["লেবেল", "alt"]], [["কিভাবে দিবা?", "w"]]], hold=2.4)],
    leaks=[2], pulse_neg=True, look={"y": 0.9})
D["06"] = dict(slug="exam-skill", src="raw/06.mp4", style="B", lay="board_r", hook=38,
    start="তোমাদের আমি ক্লাসের", end="স্ট্র্যাটেজি ম্যাটার করে",
    beats=[dict(find="তোমাদের আমি ক্লাসের", lines=[[["ছোটখাটো", "w"], ["হ্যাকস", "key"]]], sticker="💡"),
           dict(find="অটোমেটিক্যালি", lines=[[["মার্কস", "alt"], ["অটোমেটিক", "key"], ["বাড়বে", "w"]]]),
           dict(find="সেম লেভেলের", lines=[[["সেম", "key"], ["প্রিপারেশন", "w"]]]),
           dict(find="রোল অনেক আগায়ে", lines=[[["কারো রোল", "w"], ["আগায়", "key"]]], sticker="📈"),
           dict(find="পিছায় থাকে", lines=[[["কেউ", "w"], ["পিছায়", "neg"]]], sticker="📉", hold=2.2)],
    beats_late=[dict(find="হার্ডওয়ার্ক করছি", lines=[[["সবাই", "w"], ["হার্ডওয়ার্ক", "alt"], ["করে", "w"]]]),
                dict(find="স্ট্র্যাটেজি ম্যাটার", lines=[[["বাট", "w"], ["স্ট্র্যাটেজি", "key"], ["ম্যাটার করে", "w"]]], hold=1.6)],
    leaks=[3], pulse_neg=True)
D["07"] = dict(slug="bongsher-bati", src="raw/07.mp4", style="A", lay="pdf_left", hook=40,
    start="যেহেতু আমরা বলছিলাম", end="ফুলই হচ্ছে প্রজনন অঙ্গ ঠিক আছে",
    beats=[dict(find="বলছিলাম অত্যাবশ্যকীয়", lines=[[["অত্যাবশ্যকীয়", "key"], ["কেন বলছিলাম?", "w"]]], sticker="🤔"),
           dict(find="বিষয় হচ্ছে প্রজনন", lines=[[["বেঁচে থাকার জন্য", "w"], ["প্রজনন", "key"]]]),
           dict(find="ক্রিঞ্জ মিমের", lines=[[["বাংলা", "w"], ["ক্রিঞ্জ মিম", "alt"]]], sticker="😂"),
           dict(find="তোর বংশের বাতি", lines=[[["তোর", "w"], ["বংশের বাতি", "key"], ["নিভে গেল!", "neg"]]], sticker="🕯️", hold=2.6),
           dict(find="ভবিষ্যৎ প্রজন্ম", lines=[[["ভবিষ্যৎ", "w"], ["প্রজন্ম", "key"], ["নাই", "w"]]], hold=2.2)],
    leaks=[3], pulse_neg=True)
D["08"] = dict(slug="purush-ful-sigma", src="raw/08.mp4", style="D", lay="pdf_left", hook=46,
    start="তো এই দুইটার নাম", end="অসম্পূর্ণ ফুলই হবে ঠিক আছে",
    beats=[dict(find="তো এই দুইটার নাম", lines=[[["একদম", "w"], ["ঠাটা মুখস্থ", "key"], ["করে ফেলো", "w"]]]),
           dict(find="পাঁচটা স্তবকের", lines=[[["৫টা", "key"], ["স্তবকের", "w"], ["একটা নাই?", "w"]]]),
           dict(find="অসম্পূর্ণ ফুল হবে", lines=[[["অসম্পূর্ণ", "neg"], ["ফুল", "w"]]]),
           dict(find="অসম্পূর্ণ জীবন", lines=[[["যেমন আমাদের", "w"], ["অসম্পূর্ণ জীবন", "key"]]], sticker="😅"),
           dict(find="লাউ কুমড়া", lines=[[["লাউ", "alt"], ["কুমড়া", "alt"]]], sticker="🎃"),
           dict(find="মিস্টার চান্দুর", lines=[[["মিস্টার চান্দুর", "alt"], ["হাতে ফুল", "w"]]], sticker="🌹"),
           dict(find="পুরুষ ফুল এটা কি", lines=[[["পুরুষ ফুল", "key"], ["সম্পূর্ণ?", "w"]]], sticker="🤔", hold=2.6)],
    leaks=[2, 4], pulse_neg=True)
D["09"] = dict(slug="shimul-bolod-dhuti", src="recut/09.mp4", style="C", lay="board", hook=44,
    start="আচ্ছা এখন আসো", end="বাদ দাও",
    beats=[dict(find="আচ্ছা এখন আসো", lines=[[["উদাহরণ", "key"]], [["মনে রাখার গল্প", "w"]]], sticker="🧠"),
           dict(find="এক এই ওয়ার্ড", lines=[[["'এক'", "key"]], [["দিয়ে কী বুঝাই?", "w"]]]),
           dict(find="এক নাম্বার মানে", lines=[[["এক নাম্বার", "key"]], [["মানে সেরার সেরা", "w"]]], sticker="🥇"),
           dict(find="ওইটা ছিল হইতেছে জবা", lines=[[["এক নাম্বার =", "w"]], [["জবা", "key"]]], sticker="🌺"),
           dict(find="গল্প টাইপের", lines=[[["গল্প দিয়ে", "w"]], [["মনে রাখো", "alt"]]]),
           dict(find="শিমুল নামে", lines=[[["বন্ধু", "w"]], [["শিমুল", "key"]]], sticker="🧑"),
           dict(find="বোকা শোকা ঠিক", lines=[[["একটু", "w"]], [["বোকা-শোকা", "neg"]]], sticker="😂", hold=2.4)],
    leaks=[2, 4], look={"y": 0.9})
D["10"] = dict(slug="sho-vs-por-poragayon", src="recut/10.mp4", style="G", lay="board", hook=40,
    start="এরপরে আসো হচ্ছে", end="এরা হচ্ছে পর পরাগায়ন ঠিক আছে", end_at=281.5,
    beats=[dict(find="এরপরে আসো হচ্ছে", lines=[[["পরাগায়ন", "key"]]], sticker="🌼"),
           dict(find="মূল উদ্দেশ্যটা", lines=[[["মূল উদ্দেশ্য", "w"]], [["প্রজননে সাহায্য", "key"]]]),
           dict(find="মানুষের প্রজননে", lines=[[["মানুষের?", "neg"]]], sticker="🙅"),
           dict(find="কখনোই না", lines=[[["কখনোই না", "w"]], [["উদ্ভিদের!", "key"]]], sticker="🌱")],
    scene=dict(find="যৌন জননের ক্ষেত্রে", dur=6.0, items=[
        dict(kind="label", text="যৌন জনন", x=960, y=230, size=96, color="FFC233", **{"from": 0.1}),
        dict(kind="emoji", text="🌼", x=420, y=560, size=190, **{"from": 0.6}),
        dict(kind="label", text="পুং জননকোষ", x=420, y=760, size=70, color="4DD8FF", **{"from": 0.9}),
        dict(kind="emoji", text="🌸", x=1500, y=560, size=190, **{"from": 1.6}),
        dict(kind="label", text="স্ত্রী জননকোষ", x=1500, y=760, size=70, color="FF5C8A", **{"from": 1.9}),
        dict(kind="arrow", a=[620, 560], b=[1300, 560], color="FFC233", dur=0.8, **{"from": 2.8}),
        dict(kind="label", text="একসাথে আসা লাগবে", x=960, y=920, size=64, color="FFC233", **{"from": 3.8})]),
    leaks=[1], pulse_neg=True, look={"y": 0.9})
D["11"] = dict(slug="sadhu-para-porshi", src="recut/11.mp4", style="E", lay="pdf_left", hook=46,
    start="পরাগায়ন দুই ধরণের", end="পড়াশোনার বাইরে কিছুই বলিব না",
    beats=[dict(find="পরাগায়ন দুই ধরণের", lines=[[["স্ব-পরাগায়ন", "key"]], [["পর-পরাগায়ন", "alt"]]]),
           dict(find="সরিষা এবং ধুতুরা ঠিক", lines=[[["সরিষা", "key"]], [["ধুতুরা", "key"]]], sticker="🌼"),
           dict(find="ছবি শেষই হয় না", lines=[[["ছবি শেষই", "w"]], [["হয় না!", "neg"]]], sticker="😩"),
           dict(find="নিজের বাড়ির মধ্যেই এইসব", lines=[[["নিজের বাড়ির", "w"]], [["মধ্যেই", "key"]]], sticker="🏠"),
           dict(find="সাধু সাজতে", lines=[[["সে", "w"]], [["সাধু সাজতে চায়", "key"]]], sticker="😇", hold=2.4)],
    leaks=[2, 4], pulse_neg=True)
D["12"] = dict(slug="batasher-nak", src="recut/12.mp4", style="G", lay="pdf_right", hook=42,
    start="তারপর আসো পরাগায়নের", end="বৈশিষ্ট্য থাকা লাগবে ঠিক আছে",
    beats=[dict(find="তারপর আসো পরাগায়নের", lines=[[["পরাগায়নের", "w"]], [["মাধ্যম", "key"]]]),
           dict(find="পরাগরেণু স্থানান্তরের কাজ", lines=[[["পরাগরেণু", "key"]], [["কে নিয়ে যায়?", "w"]]], sticker="🐝"),
           dict(find="উপকারী বন্ধুদেরই", lines=[[["৪টা উপকারী", "w"]], [["বন্ধু", "key"]]], sticker="🤝"),
           dict(find="যদি বাতাস", lines=[[["বাতাস", "alt"]], [["= মাধ্যম", "w"]]], sticker="🌬️"),
           dict(find="বৈশিষ্ট্য কেমন", lines=[[["বৈশিষ্ট্য", "key"]], [["কেমন হবে?", "w"]]], sticker="🤔", hold=2.4)],
    pills=[dict(find="কিছু জায়গায় পোকা", text="পোকা", x=120, y=180, color="FFC233"),
           dict(find="কিছু জায়গায় মানুষ", text="মানুষ", x=120, y=290, color="4DD8FF"),
           dict(find="কিছু জায়গায় বাতাস", text="বাতাস", x=120, y=400, color="2BD9C8"),
           dict(find="কিছু জায়গায় পানি", text="পানি", x=120, y=510, color="6A5CFF")], pills_until="উপকারী বন্ধুদেরই",
    leaks=[3])
D["13"] = dict(slug="dwi-nishek-3n", src="recut/13.mp4", style="I", lay="board", hook=46,
    start="তো নালিকা নিউক্লিয়াসটা", end="কনসেপ্টের ব্যাপার স্যাপার",
    beats=[dict(find="তো নালিকা নিউক্লিয়াসটা", lines=[[["নালিকা", "key"]], [["ডিম্বকরন্ধ্র পর্যন্ত", "w"]]]),
           dict(find="গায়েব হয়ে গেছে", lines=[[["তারপর", "w"]], [["গায়েব!", "key"]]], sticker="👻"),
           dict(find="কানেকশন তো হয়ে গেছে ভাই", lines=[[["কানেকশন", "key"]], [["হয়ে গেছে", "w"]]], sticker="🔗"),
           dict(find="দুইজন আছে", lines=[[["দুইজন", "w"]], [["কে মিলবে?", "key"]]]),
           dict(find="হাততালি", lines=[[["আরেকজন কি", "w"]], [["হাততালি দিবে?", "key"]]], sticker="👏"),
           dict(find="সেকেন্ডারি নিউক্লিয়াস নাম", lines=[[["সেকেন্ডারি", "w"]], [["নিউক্লিয়াস", "key"]]], hold=2.4)],
    formulas=[dict(find="সেকেন্ডারি নিউক্লিয়াস নাম", dur=6, items=[["n + n = 2n", 1350, 330, 1450, 330, 60],
                                                                ["2n + n = 3n", 1380, 480, 1480, 480, 60]])],
    leaks=[3])
D["14"] = dict(slug="apple-prokrito-ful", src="recut/14.mp4", style="A", lay="pdf_left", hook=40,
    start="তো এখানে এই হইতেছে নিষেকের", end="এগুলো হচ্ছে অপ্রকৃত ফল",
    beats=[dict(find="তো এখানে এই হইতেছে নিষেকের", lines=[[["এই হইলো", "w"], ["নিষেক", "key"]]]),
           dict(find="ফল কেমনে তৈরি", lines=[[["ফল", "key"], ["কেমনে তৈরি হয়?", "w"]]], sticker="🍎"),
           dict(find="বিচিতে পরিণত হবে", lines=[[["ডিম্বক", "alt"], ["→", "w"], ["বিচি", "key"]]]),
           dict(find="কামড়ায়ে কামড়ায়ে", lines=[[["যেটা", "w"], ["কামড়ায়ে", "key"], ["খাও", "w"]]], sticker="😋"),
           dict(find="গর্ভাশয়ের পরিবর্তিত", lines=[[["ওইটা", "w"], ["গর্ভাশয়", "key"], ["এর রূপ", "w"]]], hold=2.4)],
    leaks=[2])
D["15"] = dict(slug="aids-vs-hiv", src="recut/15.mp4", style="I", lay="pdf_left", hook=40,
    start="এইডসের ক্ষেত্রে", end="অকার্যকর হয়ে যাচ্ছে",
    beats=[dict(find="এইডসের ক্ষেত্রে", lines=[[["AIDS", "key"]], [["একটা বেসিক", "w"]]], sticker="🧠"),
           dict(find="রোগ কোনটা", lines=[[["রোগ", "key"], ["কোনটা?", "w"]]]),
           dict(find="জীবাণু কোনটা", lines=[[["জীবাণু", "neg"], ["কোনটা?", "w"]]], sticker="🦠"),
           dict(find="ফুল ফর্ম", lines=[[["ফুল ফর্ম", "w"]], [["A I D S", "key"]]], hold=6.0)],
    formulas=[dict(find="Acquired", dur=12, items=[["Acquired", 1250, 250, 1330, 250, 64],
                                                     ["Immuno Deficiency", 1250, 360, 1330, 360, 64],
                                                     ["Syndrome", 1250, 470, 1330, 470, 64]])],
    leaks=[2], pulse_neg=True)
D["16"] = dict(slug="boier-chobi", src="raw/16.mp4", style="C", lay="board_r", hook=46,
    start="এখন তোমার বুঝতে হবে", end="বইয়ের ছবিটাই ফলো করব",
    beats=[dict(find="সব জায়গায় সব", lines=[[["সব জায়গায়", "w"]], [["সব পড়া চলে না", "key"]]]),
           dict(find="বইয়ের ছবি আছে", lines=[[["বইয়ের ছবি", "key"]], [["ব্যবহার করাই সেফ", "w"]]], sticker="📖"),
           dict(find="একেকটা টিচার", lines=[[["একেক টিচার", "w"]], [["একেক মত", "neg"]]], sticker="🤷"),
           dict(find="এক্সেপ্ট করতে বাধ্য", lines=[[["বইয়ের উত্তর", "w"]], [["মানতে বাধ্য", "key"]]]),
           dict(find="মার্ক দিতে বাধ্য", lines=[[["বইয়ের ছবি আঁকলে", "w"]], [["মার্ক দিতে বাধ্য", "key"]]], sticker="✅"),
           dict(find="পাকনামি", lines=[[["পাকনামি না", "neg"]], [["বইয়ের ছবিই", "key"]]], hold=2.4)],
    leaks=[2, 4], pulse_neg=True)
D["17"] = dict(slug="oniyoto-vs-niyoto", src="recut/17.mp4", style="D", lay="pdf_left", hook=44,
    start="এরপরে আসো পুষ্পমঞ্জরি", end="সসীম বা নির্দিষ্ট",
    beats=[dict(find="এরপরে আসো পুষ্পমঞ্জরি", lines=[[["পুষ্পমঞ্জরি", "key"]]], sticker="💐"),
           dict(find="কোনো ছাড় দিবে না", lines=[[["কোনো", "w"], ["ছাড়", "neg"], ["দিবা না", "w"]]]),
           dict(find="ছোট শাখাকে", lines=[[["ছোট শাখায়", "w"], ["ফুল", "key"], ["সাজানো", "w"]]]),
           dict(find="বৃদ্ধি অসীম", lines=[[["বৃদ্ধি", "w"], ["অসীম", "key"]]], sticker="♾️"),
           dict(find="অনিয়ত পুষ্পমঞ্জরি", lines=[[["অনিয়ত", "key"], ["পুষ্পমঞ্জরি", "w"]]], hold=2.4)],
    leaks=[2, 4], pulse_neg=True)
D["18"] = dict(slug="por-poragayon-better", src="recut/18.mp4", style="A", lay="pdf_left", hook=32,
    start="এখন আসো পর পরাগায়ন", end="উত্তম স্ব পরাগায়ন থেকে ঠিক আছে",
    beats=[dict(find="এখন আসো পর পরাগায়ন", lines=[[["পর-পরাগায়ন", "key"], ["থেকে", "w"]]]),
           dict(find="খ নাম্বারের", lines=[[["খ নম্বরের", "w"], ["প্রশ্ন", "key"]]], sticker="📝"),
           dict(find="এটা MCQ তেও", lines=[[["MCQ-তেও", "alt"], ["আসে", "w"]]]),
           dict(find="পর পরাগায়নের গুরুত্ব", lines=[[["পর-পরাগায়নের", "w"], ["গুরুত্ব", "key"]]]),
           dict(find="কোনটাকে তুমি বেটার", lines=[[["কোনটা", "w"], ["বেটার?", "key"]]], sticker="🤔"),
           dict(find="তো অবশ্যই", lines=[[["অবশ্যই", "w"], ["পর-পরাগায়ন", "key"]]], sticker="✅", hold=2.4)],
    leaks=[3])
D["19"] = dict(slug="marketing-ghorer-dim", src="recut/19.mp4", style="F", lay="pdf_left", hook=44,
    start="তো এই পর্যন্ত যা বুঝাইছি", end="মার্কেটিং কি করবো",
    beats=[dict(find="তো এই পর্যন্ত যা", lines=[[["কারো", "w"], ["কোনো সমস্যা", "key"], ["থাকার কথা না", "w"]]]),
           dict(find="থিওরি পড়াইছি", lines=[[["থিওরি", "key"], ["পড়বা", "w"]]]),
           dict(find="সাজেশন দিয়ে দিব কমেন্টে", lines=[[["সাজেশন", "key"], ["কমেন্টে", "alt"]]], sticker="📌"),
           dict(find="জাস্ট CQ টপিকটার", lines=[[["শুধু", "w"], ["CQ টপিকের", "key"], ["জন্য", "w"]]]),
           dict(find="দাগানো বই অন্যান্য", lines=[[["সব অধ্যায়ের", "w"], ["দাগানো বই", "key"]]], sticker="📚"),
           dict(find="ড্রাইভ লিংক", lines=[[["কমেন্টের", "w"], ["ড্রাইভ লিংকে", "alt"]]], sticker="🔗", hold=2.4)],
    headlines=[dict(find="দাগানো বই তো দিয়ে দিব", dur=3.2, text="দাগানো বই + সাজেশন", y=300, size=120)],
    leaks=[2])
D["20"] = dict(slug="medical-seniors", src="recut/20.mp4", style="B", lay="board", hook=44,
    start="তোমরা আবার মন খারাপ", end="খারাপই লাগে",
    beats=[dict(find="তোমরা আবার মন খারাপ", lines=[[["মন খারাপ", "key"], ["কইরো না", "w"]]], sticker="🥺"),
           dict(find="তোমরা তো SSC", lines=[[["তোমরা", "w"], ["SSC '২৭, '২৮", "alt"]]]),
           dict(find="মেডিকেল ভর্তি", lines=[[["কালকে", "w"], ["মেডিকেল", "key"], ["ভর্তি পরীক্ষা", "w"]]], sticker="🩺"),
           dict(find="লাস্ট ক্লাস", lines=[[["আজকে", "w"], ["লাস্ট ক্লাস", "neg"]]]),
           dict(find="দুঃখ কষ্টের", lines=[[["একটু", "w"], ["দুঃখ-কষ্টে", "key"], ["আছি", "w"]]], sticker="😔"),
           dict(find="সবাই তো পাবে না", lines=[[["সবাই তো", "w"], ["পাবে না", "neg"]]]),
           dict(find="খারাপই লাগে", lines=[[["খারাপই", "key"], ["লাগে", "w"]]], sticker="💔", hold=1.2)],
    leaks=[2, 4])
D["21"] = dict(slug="polar-body", src="recut/21.mp4", style="E", lay="board", hook=42,
    start="এটাকে বলতেছি আমরা স্ত্রী", end="একটা কোষ অবশিষ্ট থাকে",
    beats=[dict(find="এটাকে বলতেছি আমরা স্ত্রী", lines=[[["স্ত্রী রেণু", "key"]], [["মাতৃকোষ", "w"]]]),
           dict(find="মায়োসিস প্রক্রিয়ায় বিভাজিত হচ্ছে ঠিক", lines=[[["মায়োসিস", "key"]], [["বিভাজন", "w"]]], sticker="✂️"),
           dict(find="চারটা কোষ তৈরি", lines=[[["১টা থেকে", "w"]], [["৪টা কোষ", "key"]]]),
           dict(find="হ্যাপ্লয়েড প্রকৃতির", lines=[[["সবগুলো", "w"]], [["হ্যাপ্লয়েড", "alt"]]], hold=2.4)],
    leaks=[2])
D["22"] = dict(slug="bohi-vs-ontonishek", src="recut/22.mp4", style="G", lay="board", hook=42,
    start="অন্তঃনিষেক এবং বহিঃনিষেকের", end="কতগুলা MCQ আসছে",
    beats=[dict(find="অন্তঃনিষেক এবং বহিঃনিষেকের", lines=[[["অন্তঃনিষেক", "key"]], [["vs বহিঃনিষেক", "alt"]]]),
           dict(find="মাছের কথা", lines=[[["মাছের", "w"]], [["উদাহরণ", "key"]]], sticker="🐟"),
           dict(find="স্ত্রী রুই মাছ পানির", lines=[[["স্ত্রী রুই", "key"]], [["ডিম ছেড়ে দেয়", "w"]]], sticker="🥚"),
           dict(find="এ চলে গেছে", lines=[[["তারপর", "w"]], [["চলে গেছে!", "neg"]]], sticker="👋", hold=2.2)],
    scene=dict(find="বহিঃনিষেক হইতেছে", dur=5.0, items=[
        dict(kind="label", text="বহিঃনিষেক", x=960, y=220, size=100, color="4DD8FF", **{"from": 0.1}),
        dict(kind="emoji", text="🐟", x=560, y=560, size=200, **{"from": 0.6}),
        dict(kind="emoji", text="💧", x=1360, y=560, size=170, **{"from": 1.2}),
        dict(kind="arrow", a=[720, 560], b=[1220, 560], color="FFC233", dur=0.7, **{"from": 1.8}),
        dict(kind="label", text="দেহের বাইরে মিলন", x=960, y=850, size=72, color="FFC233", **{"from": 2.6})]),
    leaks=[2], pulse_neg=True)
D["23"] = dict(slug="pregnancy-mcq", src="recut/23.mp4", style="I", lay="pdf_left", hook=40,
    start="যে সময় পর্যন্ত বাচ্চা", end="১২ সপ্তাহে গঠিত হয় ঠিক আছে",
    beats=[dict(find="গর্ভাবস্থা তো", lines=[[["এটাই", "w"]], [["গর্ভাবস্থা", "key"]]], sticker="🤰"),
           dict(find="কতদিন পর্যন্ত", lines=[[["কতদিন", "key"], ["থাকে?", "w"]]]),
           dict(find="৩৮ থেকে ৪০", lines=[[["৩৮-৪০", "key"]], [["সপ্তাহ", "w"]]], sticker="⭐", hold=3.0),
           dict(find="ইমপ্লান্টেশনের এই সময়টা", lines=[[["ইমপ্লান্টেশন", "alt"]], [["MCQ-তে ইম্পর্টেন্ট", "w"]]]),
           dict(find="১২ নাম্বার সপ্তাহে", lines=[[["১২ নম্বর", "key"]], [["সপ্তাহে কী হয়?", "w"]]], hold=2.4)],
    formulas=[dict(find="৩৮ থেকে ৪০", dur=6, items=[["38 – 40 weeks", 1300, 300, 1400, 300, 66]])],
    leaks=[3])
D["24"] = dict(slug="closing-announcement", src="recut/24.mp4", style="H", lay="pdf_left", hook=46,
    start="আমাদের সবগুলো টপিকই", end="সাহায্য করব", end_at=208.75,
    card=dict(dur=3.6, title="জীবের প্রজনন: শেষ!", chips=["CQ টপিক", "MCQ সাজেশন", "দাগানো বই"]),
    beats=[dict(find="দাগানো বইয়ের", lines=[[["দাগানো বইয়ের", "w"], ["PDF", "key"]]], sticker="📄"),
           dict(find="একদম ফাটায়", lines=[[["MCQ", "key"], ["ফাটায় ফেলবা", "alt"]]], sticker="💥"),
           dict(find="সাজেশন থেকে CQ", lines=[[["এখন", "w"], ["CQ টপিক", "key"], ["চেক", "w"]]], sticker="✅"),
           dict(find="অধ্যায়টা ভালোমতন শেষ", lines=[[["অধ্যায়", "w"], ["শেষ!", "alt"]]], sticker="🎉"),
           dict(find="MCQ বুস্টার", lines=[[["MCQ বুস্টার", "key"], ["ক্লাস", "w"]]], hold=2.4)],
    leaks=[3])


def silences(src, cache={}):
    """[(start, end)] pauses in the clip's audio (-35 dB, >= 0.15 s)"""
    if src not in cache:
        import subprocess
        o = subprocess.run(["ffmpeg", "-nostdin", "-i", src, "-af", "silencedetect=n=-35dB:d=0.15", "-vn", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", o)]
        en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", o)]
        cache[src] = list(zip(st, en))
    return cache[src]


def load(p):
    return [w for w in json.load(open(p)) if w[2]]


def find(words, phrase, after=0.0, last=False):
    """(start, end, index) of the first (or last) run of aligned words matching phrase after `after` seconds"""
    q = clean(phrase).split()
    hits = []
    for i in range(len(words) - len(q) + 1):
        if words[i][0] < after:
            continue
        if all(words[i + k][2] == q[k] for k in range(len(q))):
            hits.append((words[i][0], words[i + len(q) - 1][1], i))
    if not hits:   # loose fallback: first word only
        hits = [(w[0], w[1], i) for i, w in enumerate(words) if w[0] >= after and w[2] == q[0]]
    if not hits:
        return None
    return hits[-1] if last else hits[0]


def build(n, wd, out):
    d = D[n]; lay = LAY[d["lay"]]
    words = load(os.path.join(wd, f"{n}.json"))
    s = find(words, d["start"])
    # end_at: a fixed end (raw-clip seconds) for when the last words fall outside the aligned windows
    e = (d["end_at"] - 0.25, d["end_at"] - 0.25) if "end_at" in d else find(words, d["end"], last=True)
    if not s or not e:
        print(f"{n}: start/end words not found: start={bool(s)} end={bool(e)}"); return
    sil = silences(os.path.join(os.path.dirname(os.path.abspath(wd)), d["src"]))
    # start: inside the pause just before the first word (else 0.2 s before it)
    pre = [(a, b) for a, b in sil if s[0] - 0.9 <= b <= s[0] + 0.35]
    start = round(max(0.0, max(pre[-1][1] - 0.15, (pre[-1][0] + pre[-1][1]) / 2) if pre else s[0] - 0.2), 2)
    # end: inside the pause right after the last word (else 0.25 s after it)
    post = [(a, b) for a, b in sil if e[1] - 0.35 <= a <= e[1] + 0.9]
    end = round(post[0][0] + min(0.35, (post[0][1] - post[0][0]) / 2) if post else e[1] + 0.25, 2)
    rel = lambda t: round(t - start, 2)
    spec = dict(source=d["src"].split("/")[-1], start=start, end=end, style=d["style"], hook=d["hook"],
                dark_intro={"dur": 2.6, "band": 0.24})
    beats, after, warn = [], s[0] - 0.01, []
    for b in d["beats"]:
        h = find(words, b["find"], after)
        if not h:
            warn.append(b["find"]); continue
        nw = sum(len(x[0].split()) for ln in b["lines"] for x in ln)
        spread = round(min(1.8, max(0.5, 0.32 * nw)), 2)
        bb = dict(at=max(0.15, rel(h[0]) - 0.08), spread=spread, hold=b.get("hold", 2.0), lines=b["lines"])
        if b.get("sticker"):
            bb["sticker"] = b["sticker"]; bb["sticker_xy"] = d.get("sticker", lay["sticker"])
        beats.append(bb); after = h[0] + 0.1
    for b in d.get("beats_late", []):
        h = find(words, b["find"], after)
        if not h:
            warn.append(b["find"]); continue
        nw = sum(len(x[0].split()) for ln in b["lines"] for x in ln)
        beats.append(dict(at=rel(h[0]) - 0.08, spread=round(min(1.8, max(0.5, 0.32 * nw)), 2),
                          hold=b.get("hold", 2.0), lines=b["lines"], late=True))
    for i in range(len(beats) - 1):   # never overlap the next caption
        room = beats[i + 1]["at"] - beats[i]["at"] - beats[i]["spread"] - 0.12
        beats[i]["hold"] = round(max(0.35, min(beats[i]["hold"], room)), 2)
    spec["beats"] = beats
    hb = [b for b in beats if not b.get("late")]
    for b in beats: b.pop("late", None)
    hook = min(d["hook"], rel(end))
    if hb:
        last = hb[-1]; hook = max(hook, min(rel(end), last["at"] + last["spread"] + last["hold"] + 0.4))
    spec["hook"] = round(hook, 2)
    # zoom rhythm: punch in on every other caption, back out on the next; settle at 1.0 before the hook ends
    z, zl = [[0, 1.0]], [1.1, 1.14, 1.08, 1.12]
    for i, b in enumerate(hb[1:], 1):
        z.append([b["at"], zl[(i // 2) % 4] if i % 2 else 1.0])
    z.append([round(hook - 0.6, 2), 1.0])
    spec["zooms"] = z; spec["zoom_center"] = d.get("zc", lay["zc"])
    spec["leaks"] = [round(beats[i]["at"] - 0.1, 2) for i in d.get("leaks", []) if i < len(beats)]
    spec["pulse"] = [[b["at"] + 0.2, "red"] for b in beats
                     if d.get("pulse_neg") and any(r == "neg" for ln in b["lines"] for _, r in ln)]
    look = dict(lay["look"]); look.update(d.get("look", {})); spec["look"] = look
    for hl in d.get("headlines", []):
        h = find(words, hl["find"], s[0])
        if h:
            spec.setdefault("headlines", []).append(dict(at=rel(h[0]), end=rel(h[0]) + hl["dur"], text=hl["text"],
                                                         **{k: hl[k] for k in ("sub", "y", "size", "x") if k in hl}))
        else:
            warn.append(hl["find"])
    if d.get("scene"):
        sc = d["scene"]; h = find(words, sc["find"], s[0])
        if h:
            spec["scene"] = dict(at=rel(h[0]), end=rel(h[0]) + sc["dur"], items=sc["items"])
        else:
            warn.append(sc["find"])
    if d.get("pills"):
        stop = find(words, d["pills_until"], s[0])
        for p in d["pills"]:
            h = find(words, p["find"], s[0])
            if h:
                spec.setdefault("pills", []).append(dict(at=rel(h[0]), end=rel(stop[0]) + 2.5 if stop else rel(h[0]) + 6,
                                                         x=p["x"], y=p["y"], text=p["text"], color=p["color"]))
            else:
                warn.append(p["find"])
    for f in d.get("formulas", []):
        h = find(words, f["find"], s[0])
        if h:
            spec.setdefault("formulas", []).append(dict(at=rel(h[0]), end=rel(h[0]) + f["dur"], items=f["items"], outline=True))
        else:
            warn.append(f["find"])
    if d.get("card"):
        c = d["card"]; spec["card"] = dict(at=0.0, end=c["dur"], title=c["title"], chips=c["chips"])
    for name, ph, off, gain in d.get("sfx", []):
        h = find(words, ph, s[0])
        if h:
            spec.setdefault("sfx", []).append([name, max(0.0, rel(h[0]) + off), gain])
    json.dump(spec, open(os.path.join(out, f"{n}-{d['slug']}.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{n} {d['style']} {start:.2f}-{end:.2f} ({end - start:.1f}s) first@{beats[0]['at'] if beats else '-'}"
          f" beats {len(beats)}/{len(d['beats'])}"
          + (f"  MISSING: {warn}" if warn else ""))


if __name__ == "__main__":
    wd, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for n in (sys.argv[3:] or sorted(D)):
        if os.path.exists(os.path.join(wd, f"{n}.json")):
            build(n, wd, out)
