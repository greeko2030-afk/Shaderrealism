# Real Depth (Minecraft 1.21.1, Fabric)

শেডার ছাড়াই ব্লকে **স্থির (fixed) 3D গভীরতা**। প্রতিটা ব্লকের মডেলে আসল জ্যামিতি আছে (খাঁজ, উঁচু-নিচু),
তাই FPS-এর উপর চাপ কম এবং রিয়েল-টাইমে কিছু compile হয় না। পরে হালকা শেডার (Iris) যোগ করলে এই খাঁজে আলো-ছায়া পড়বে।

## ব্লক
| ব্লক | কী আছে |
|---|---|
| Real Bricks | ইটের দেয়াল, ভেতরে সরানো (raked) মর্টার জয়েন্ট, running bond |
| Stone Setts | গ্রানাইট sett-এর রাস্তা, জয়েন্টের মর্টার উপরিতলের নিচে (শুধু উপরের তল) |
| Bark Log | গাছের বাকলের প্লেট ও খাঁজ |

Creative ট্যাবের নাম: **Real Depth**।
সারভাইভালে: Real Bricks ← `bricks` (stonecutter), Stone Setts ← `granite` (stonecutter), Bark Log ← `oak_log` (crafting)।

## স্কেল
- 1 ব্লক = 1 মিটার = 16 unit, তাই **1 unit = 62.5 মিমি**।
- বাস্তবে ইটের জয়েন্ট ~5-10 মিমি গভীর, যা 1 unit-এর 1/6-এরও কম। তাই শুধু *গভীরতা* `DEPTH_BOOST = 3.0` গুণ বাড়ানো হয়েছে।
  `tools/generate_assets.py`-তে এই সংখ্যা বদলে (1.0 = একদম বাস্তব) আবার চালাও।

## GitHub Actions দিয়ে বানানো
1. GitHub-এ নতুন repo খোলো, এই ফোল্ডারের সব ফাইল push করো।
2. **Actions** ট্যাবে `build` workflow চলবে।
3. শেষ হলে সেই run-এর **Artifacts → realdepth-mod** থেকে `.jar` নামাও।
4. Minecraft 1.21.1 + **Fabric Loader** + **Fabric API** থাকলে jar-টা `mods` ফোল্ডারে রাখো।

> Build ব্যর্থ হলে Actions-এর error log আমাকে পাঠাও। `gradle.properties`-এর Fabric API / Loader ভার্সন
> না মিললে শুধু ওই লাইন বদলালেই হয়।

## মডেল/টেক্সচার আবার বানানো
```
pip install pillow
python tools/generate_assets.py
```
টেক্সচারগুলো (16x16) সাধারণ placeholder। নিজের ভালো টেক্সচার দিয়ে
`src/main/resources/assets/realdepth/textures/block/`-এর ফাইল বদলে নাও (নাম একই রাখলে মডেল ঠিক থাকবে)।

## মাপের উৎস (সারসংক্ষেপ)
- **ইট**: UK ইট 215 × 102.5 × 65 মিমি, মর্টার জয়েন্ট 10 মিমি (Wikipedia: Brick; Taylor Maxwell, *Designing to Brickwork Dimensions*)।
  Recessed/raked জয়েন্ট ≥ 5 মিমি ভেতরে (designingbuildings.co.uk, *Pointing brickwork*); ভারতীয় কোড IS 2212 জয়েন্ট 10 মিমি পর্যন্ত raked করতে বলে
  → এখানে **10 মিমি** ধরা হয়েছে। Bucket-handle জয়েন্ট সর্বোচ্চ 4 মিমি (Architizer)।
- **গ্রানাইট sett**: সাধারণ আকার 100 মিমি চওড়া × 200/250/300 মিমি লম্বা, জয়েন্ট 10-15 মিমি (Camden Council spec; Travis Perkins)।
  Shropshire Council ডিটেইলে জয়েন্টের মর্টার sett-এর উপরিতল থেকে **5 মিমি নিচে** → এখানে **5 মিমি**।
- **ওক বাকল**: পরিণত ওকের বাকলের প্লেট গড়ে ~9.3 সেমি লম্বা × 2.2 সেমি চওড়া (USPTO plant patent, 'Tabor' oak)।
  খাঁজের **গভীরতার সংখ্যা পাওয়া যায়নি**, তাই 15 মিমি **অনুমান**। প্লেট বড় করে (প্রায় 3-4 গুণ) রাখা হয়েছে যাতে মডেল হালকা থাকে।

## জানা সীমা
- ইট 4টা/ব্লক ও 13 সারি/ব্লক ধরা হয়েছে (আসলে 4.44 ও 13.33), যাতে প্যাটার্ন ব্লকের সীমানায় জোড়া লাগে।
- ইটের মডেলে ~233টা element; দেয়াল খুব বড় হলে low-end PC-তে Sodium থাকলে ভালো।
- এই প্রজেক্ট এখনো গেমে চালিয়ে পরীক্ষা করা হয়নি (বানানোর জায়গায় ইন্টারনেট ছিল না)।
