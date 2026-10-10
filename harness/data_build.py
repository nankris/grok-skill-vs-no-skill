"""Write synthetic task files under data/. No model calls.

Chapter timestamps are generated from fixed line durations so the gold
section boundaries are known before any Grok run.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

INTRA_GAP = 0.35
INTER_GAP = 4.0

PACKAGES = [
    {
        "id": "pkg01-transcribe",
        "label": "Laptop transcription test",
        "body": """\
# Video brief: one laptop transcription test

This brief is synthetic. Use only the facts written here. Do not look anything up. If you use a digit, copy it from this brief. Do not calculate a new figure.

The creator recorded one test of a local transcription app they call PlainScribe. It is not a product review of any other app.

Hardware: a 2020 laptop with 16 GB of RAM, on battery, nothing else heavy running.

Source audio: a 47-minute lecture the creator already had. They did not record the lecture for this video.

What they timed: PlainScribe finished the whole file in 6 minutes 20 seconds. They also write that duration as 6:20.

What they checked: the first 2 minutes of the transcript, by ear, against the audio. In that slice the app wrote the speaker as Dr Barra. The lecture introduction says Dr Ibarra. That is 1 name error. They also marked 3 other small word errors in the same 2-minute slice (a repeated "the", a missed "not", and "neural" written as "neutral").

What they did not do: they did not score the other 45 minutes, they did not try a second lecture, and they did not compare PlainScribe with any cloud tool.

On-screen plan: the desktop app, the file name, a timer, and the Dr Ibarra line side by side with the bad transcript line. Faceless. The creator's own voice.

Viewer this is for: someone who wants a local transcript of a long recording and cares whether a single laptop test is enough to trust it.
""",
    },
    {
        "id": "pkg02-sourdough",
        "label": "Three bulk-ferment times",
        "body": """\
# Video brief: three loaves, three bulk times

This brief is synthetic. Use only the facts written here. Do not look anything up. If you use a digit, copy it from this brief. Do not calculate a new figure.

The creator baked 3 loaves from one starter on one Saturday. Same flour, same 72% hydration, same salt. The only change was bulk ferment at 24 C: 4 hours, 6 hours, and 8 hours.

Bake for every loaf: 230 C, 20 minutes covered, then 20 minutes uncovered.

What happened, as they show it:
- The 4-hour loaf was dense and the score marks barely opened.
- The 6-hour loaf had the best oven spring of the three and an open crumb in the center slice.
- The 8-hour loaf spread and the crown collapsed a little as it cooled.

They did not change flour brand, they did not try a fridge retard, and they did not weigh the loaves after baking. Room temperature was the kitchen thermometer reading 24 C, not a lab chamber.

On-screen plan: the three bowls labeled 4, 6, and 8, then the three baked loaves cut in half. No one's face.

Viewer this is for: a home baker who already has a starter and wants the bulk time the creator would repeat, with the two loaves that went wrong left in the frame.
""",
    },
    {
        "id": "pkg03-tomatoes",
        "label": "Balcony tomato tally",
        "body": """\
# Video brief: 90 days of balcony tomatoes

This brief is synthetic. Use only the facts written here. Do not look anything up. If you use a digit, copy it from this brief. Do not calculate a new figure.

The creator grew 4 plants of a patio variety they call Balcony Red, in one south-facing apartment balcony, for 90 days from transplant.

Water: every morning, 1.5 liters shared across the four pots, more only if the saucers were dry by evening. Feed: a store tomato feed every 14 days.

Harvest they weighed at the end: 11.4 kg of fruit from all 4 plants together. They did not weigh each plant separately.

The plant in the windy corner got blossom-end rot on the first two trusses. The other 3 plants did not. They show the rotten fruit rather than hiding it.

What they did not do: no soil test, no comparison variety, no claim this yield repeats next year. The 11.4 kg figure is one season on this balcony.

On-screen plan: the four pots on day 1, the corner plant with rot, and the kitchen scale on the last harvest day. Hands only.

Viewer this is for: someone with a balcony and no garden who wants the actual tally, including the plant that failed.
""",
    },
    {
        "id": "pkg04-barbell",
        "label": "First barbell session notes",
        "body": """\
# Video brief: notes from one barbell session

This brief is synthetic. Use only the facts written here. Do not look anything up. If you use a digit, copy it from this brief. Do not calculate a new figure.

This is the creator's first session with a barbell, in a garage, filmed as notes. It is not a program and not advice to copy the weights.

Lifts they actually did, after a 10-minute empty-bar warm-up:
- Squat 40 kg, 3 sets of 5.
- Bench 30 kg, 3 sets of 5.
- Deadlift 50 kg, 3 sets of 5.

The whole session, warm-up included, took 48 minutes.

The cue that fixed the squat on the last set: knees track over the mid-foot. They say the earlier sets had the knees collapsing inward, and they show that rep next to the later one.

What they did not do: no one-rep max, no second session, no claim these weights are a starting point for anyone else. They had lifted dumbbells before. This was the first barbell day.

On-screen plan: side view of the three lifts, the clock, and the knee cue replay. Face out of frame.

Viewer this is for: a beginner who wants to see one real first session, weights and mistakes included, not a montage.
""",
    },
    {
        "id": "pkg05-train",
        "label": "Lisbon to Porto by train",
        "body": """\
# Video brief: one Lisbon to Porto train ride

This brief is synthetic. Use only the facts written here. Do not look anything up. If you use a digit, copy it from this brief. Do not calculate a new figure.

The creator took one Intercidades train from Lisbon to Porto. Scheduled ride: 3 hours 8 minutes. It arrived 6 minutes late.

Ticket: 31.90 euros, bought the day before at the station machine. Seat: carriage 3, window, facing backward.

What is out the window, in order, as they filmed it: the Tagus river leaving Lisbon, then dry hills, then the Douro river on the approach to Porto. There was no cafe car. They brought a sandwich from the station that cost 4 euros.

They did not try the faster service, they did not ride it in the other direction, and they did not film inside the station beyond the platform departure.

On-screen plan: the ticket, the seat, three window shots in that order, and the arrival board showing the 6-minute delay. The creator is heard and not shown.

Viewer this is for: someone deciding whether this particular daytime train is worth 31.90 euros for the view, not a full Portugal guide.
""",
    },
]


def _lines(pairs):
    return [(dur, text) for dur, text in pairs]


CHAPTERS = [
    {
        "id": "ch01-booksale",
        "label": "Library book sale",
        "sections": [
            ("why the sale", _lines([
                (14, "This Saturday sale keeps the reading room open. Last year the weekend raised 1840 dollars."),
                (13, "Everything on the tables was donated during the month. Nothing here is from a shop."),
                (12, "I am volunteering at the sorting table so you can see the job before the doors open."),
                (12, "The sale itself is Saturday and Sunday. Setup is Friday night after the library closes."),
            ])),
            ("sorting donations", _lines([
                (13, "Donations land in three carts: fiction, children's books, and everything else."),
                (14, "Children's books go by picture books, then early readers, then chapter books."),
                (13, "Fiction is only novels. Short story collections sit with everything else on purpose."),
                (12, "If a book is moldy or missing a cover, it never reaches a table. It goes straight to recycling."),
            ])),
            ("pricing", _lines([
                (14, "Paperbacks are 2 dollars. Hardcovers are 4 dollars. That is the whole price list."),
                (13, "A separate box holds damaged but readable copies at the same prices, marked with a dot."),
                (12, "We do not price by author or by how famous the title is. Speed matters more than haggling."),
                (13, "Volunteers write the price in pencil on the first page so the checkout line can move."),
            ])),
            ("opening rush", _lines([
                (14, "Doors open at 9:00. About 60 people were waiting on the steps this morning."),
                (13, "The first hour is the rush. After that, people browse instead of grabbing."),
                (12, "Checkout is a cash box and a card reader on one table by the exit."),
                (12, "We ask buyers to leave large bags at the desk so the aisles stay walkable."),
            ])),
            ("midday restock", _lines([
                (13, "At noon we refill the fiction table from the back room, which still has unopened boxes."),
                (14, "Children's books sell down fastest, so that table gets the first restock."),
                (12, "The everything-else table barely moves. Cookbooks and travel guides sit there."),
                (12, "Restock is just carrying crates. We do not re-sort what is already on a table."),
            ])),
            ("leftovers", _lines([
                (14, "Sunday at 3:00 we stop selling. Unsold books are boxed for a literacy nonprofit."),
                (13, "The nonprofit collects them Monday morning. We do not store them at the library."),
                (12, "Anything still moldy, or too damaged to read, stays in the recycling bin."),
                (13, "The reading room's share is the cash from the weekend, which we count before we lock up."),
            ])),
        ],
    },
    {
        "id": "ch02-faucet",
        "label": "Kitchen faucet replacement",
        "sections": [
            ("the drip", _lines([
                (14, "The kitchen faucet has dripped since March. It is about one drop a second into the sink."),
                (13, "The handle also sticks halfway, so a small stream is hard to set."),
                (12, "I bought a replacement faucet for 64 dollars. The box is on the counter."),
                (12, "This video is the swap in this one sink. I am not a plumber."),
            ])),
            ("tools", _lines([
                (14, "On the towel: a basin wrench, an adjustable wrench, and a roll of plumber's tape."),
                (13, "I also have a flashlight, a small bowl for screws, and two dry cloths."),
                (12, "The new faucet includes two supply lines. I am not reusing the old hoses."),
                (12, "Water is still on while I lay the tools out. The shutoff comes next, not yet."),
            ])),
            ("shutoff", _lines([
                (14, "Under the sink are two angle stops, one for hot and one for cold. Both get turned clockwise."),
                (13, "I open the faucet to let the standing water drain before I loosen anything."),
                (12, "A little water still sits in the lines. The bowl catches it."),
                (12, "If an angle stop had not moved, I would have stopped and called someone. Both moved."),
            ])),
            ("removal", _lines([
                (14, "The old faucet is held by two mounting nuts under the deck. The basin wrench reaches them."),
                (13, "They were crusted. I soaked the threads and then turned them slowly so the studs would not snap."),
                (12, "Once the nuts are off, the old body lifts out from above. The old supply lines come with it."),
                (13, "I scrape the old putty off the sink deck so the new gasket can sit flat."),
            ])),
            ("install", _lines([
                (14, "The new gasket goes on first. Then I set the faucet, centered on the same three holes."),
                (13, "From underneath I tighten the new mounting hardware by hand, then a half turn with the wrench."),
                (13, "Plumber's tape goes on the shutoff threads. Then the new supply lines thread on."),
                (12, "I do not crank the lines. The instructions say hand tight plus a quarter turn."),
            ])),
            ("leak check", _lines([
                (14, "Angle stops open slowly. I watch both joints for 2 minutes with the flashlight."),
                (13, "The spout runs clear, the handle no longer sticks, and the drip is gone."),
                (12, "One joint wept a single bead. A quarter turn on that nut stopped it, and I watched again."),
                (13, "The 64 dollar faucet is in. The old one is in a bag for the metal recycling, not the trash."),
            ])),
        ],
    },
    {
        "id": "ch03-radio",
        "label": "Campus radio rundown",
        "sections": [
            ("cold open", _lines([
                (13, "You are listening to the Wednesday show. We are live in the campus studio at 19:00."),
                (14, "Today's guest is Mina Shah, the student union transport officer. She is in the chair across the desk."),
                (12, "We will talk about the night bus, then play two songs, then read three campus notices."),
                (12, "I am the host. The board is in front of me and the mic is already open."),
            ])),
            ("night bus interview", _lines([
                (14, "Mina says night bus route 4 now ends at 12:40, not at 1:10 as the old poster claimed."),
                (14, "The last trip leaves the library stop at 12:40. If you miss it, there is no later campus bus."),
                (13, "She asks riders to check the union page, because the PDF on the old poster is the one that is wrong."),
                (12, "We do not have a recording from the bus company. This is Mina's update from the union meeting."),
            ])),
            ("first song", _lines([
                (13, "First song is an instrumental the station library tags as late-night study music."),
                (12, "I picked it because the interview was all times and stops, and the next ten minutes should be quiet."),
                (13, "No lyrics in this one, so I am not reading any words on air. The track runs and then we come back."),
                (12, "When we return, the three notices are printed on a single sheet in front of me."),
            ])),
            ("campus notices", _lines([
                (14, "Notice one: the climbing wall is closed Thursday for a bolt inspection."),
                (13, "Notice two: the volunteer fair moves from the quad to the gym if it rains."),
                (13, "Notice three: yearbook photo retakes are Friday at the studio down the hall, by appointment."),
                (12, "That is the whole sheet. I am not adding events that are not printed on it."),
            ])),
            ("second song", _lines([
                (13, "Second song is a campus band demo the band dropped in our box this week."),
                (12, "They asked us to play the first track only. The rest of the demo stays in the box."),
                (13, "I say their name on air once, then let the track run without talking over the chorus."),
                (12, "After this we sign off. There is no third song tonight."),
            ])),
            ("sign off", _lines([
                (13, "Next week's show is the same slot, Wednesday at 19:00, with a different guest."),
                (12, "Mina's route 4 time again, so nobody has to rewind: the last bus is 12:40."),
                (12, "I clear the board, hang the headphones up, and the studio light goes off."),
                (12, "Thanks for listening. The show is over when the light is off, not before."),
            ])),
        ],
    },
    {
        "id": "ch04-flat",
        "label": "Bicycle flat repair",
        "sections": [
            ("the flat", _lines([
                (14, "The rear wheel went soft on the way home. I walked the last two blocks and I am fixing it in the kitchen."),
                (13, "It is the rear tire, not the front. The bike is upside down on the mat."),
                (12, "I want the whole repair on camera, including the search for the hole."),
                (12, "I have done this before. This is one flat, not a shop tutorial with a stand."),
            ])),
            ("wheel off", _lines([
                (14, "The quick release opens by hand. The brake stays as it is because this bike has disc brakes and the wheel clears."),
                (13, "I set the gear to the smallest cog before the wheel comes out so the chain is slack."),
                (12, "The wheel is on the table. The tire levers are the plastic ones from the saddle bag."),
                (12, "One bead comes off first. Then the tube can come out without pinching a second hole into it."),
            ])),
            ("find the hole", _lines([
                (14, "I pump a little air back into the tube and listen. The hiss is near the valve side."),
                (13, "A thorn about 5 mm long is still stuck in the tire. That is the culprit."),
                (13, "I mark the tube with a pen at the leak, then pull the thorn out of the tire so it cannot repuncture."),
                (12, "I run a finger around the inside of the tire. I do not find a second sharp thing."),
            ])),
            ("patch", _lines([
                (14, "The patch kit is the one that lives under the seat. I scuff the tube, glue it, and wait until the glue looks dull."),
                (13, "The patch goes on the pen mark. I press it for a full minute with my thumb."),
                (12, "A quick inflate confirms the hiss is gone. I let most of that air back out before remounting."),
                (12, "The patch is on the tube, not a tire boot. The tire itself was not cut, only punctured by the thorn."),
            ])),
            ("inflate", _lines([
                (14, "The sidewall says 55 psi. That is the number I pump to, with a floor pump and a gauge."),
                (13, "Both beads have to sit evenly. I check the line molded into the tire all the way around."),
                (12, "The wheel goes back in, the quick release closes, and the chain is on the small cog as I left it."),
                (12, "I spin the wheel once. It does not rub the frame."),
            ])),
            ("test ride", _lines([
                (14, "The test is the same two blocks I walked. The rear tire holds."),
                (13, "From the first hiss to the test ride was about 25 minutes in the kitchen."),
                (12, "The thorn is on the table so I can show it. It is about 5 mm, as I said."),
                (13, "I put the patch kit back under the seat before I lock the bike. That is the end of the repair."),
            ])),
        ],
    },
    {
        "id": "ch05-hike",
        "label": "Weekend hike plan",
        "sections": [
            ("the trail", _lines([
                (14, "The plan is the ridge loop. The map card says 7.4 km with 180 m of climb."),
                (13, "It is an out-and-back only if the ridge is closed. The loop is the plan we are packing for."),
                (12, "I have walked it once in dry weather. This video is the plan for Saturday, filmed on Thursday."),
                (12, "Nobody is on the trail in this video. This is the kitchen table and the map."),
            ])),
            ("the group", _lines([
                (13, "Six people said yes. Two of them have not hiked this loop before."),
                (13, "We are not bringing dogs. One person asked, and the group already said no."),
                (12, "The slowest pace sets the pace. We agreed on that in the chat, and I am repeating it here."),
                (12, "If someone cancels Friday, we still go. We do not need all 6 to start."),
            ])),
            ("gear", _lines([
                (14, "Each person carries at least 1 liter of water. I am bringing 2 liters because I drink fast."),
                (13, "Layers: a wind shirt. The ridge is exposed and the trees stop halfway up."),
                (12, "Shoes with tread, not the city sneakers from last time. I am showing the pair I will wear."),
                (12, "A small light stays in the bag even though we plan to be down before dark."),
            ])),
            ("food", _lines([
                (13, "Lunch is shared and cold. No stoves. The fire rules on this ridge do not allow them anyway."),
                (13, "I am bringing oranges and a loaf to split. Other people are bringing cheese and nuts."),
                (12, "No plan to buy food on the trail. There is no shop at the trailhead."),
                (12, "Snacks stay in a bag we can close. The map card mentions crows at the summit bench."),
            ])),
            ("weather", _lines([
                (14, "The forecast for Saturday is a high of 17 C, wind on the ridge, and a 20 percent chance of rain."),
                (13, "20 percent is not zero, so the wind shirt is also the rain layer. We are not bringing umbrellas."),
                (12, "If the morning update shows storms, we cancel in the group chat before 6:30."),
                (12, "I am reading the forecast off my phone on the table. I am not guessing a number."),
            ])),
            ("meetup", _lines([
                (14, "Meeting point is the station north exit at 7:15. The train we want leaves at 7:28."),
                (13, "From the station it is one stop to the trailhead village, then a 10-minute walk to the signboard."),
                (12, "I will wait at the north exit until 7:20 and then go through the gate."),
                (13, "That is the whole plan: ridge loop, 6 people, station north exit, 7:15."),
            ])),
        ],
    },
]


def srt_timestamp(t: float) -> str:
    ms = int(round(t * 1000))
    if ms < 0:
        ms = 0
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def build_srt(sections):
    t = 0.0
    cues = []
    boundaries = []
    for si, (name, lines) in enumerate(sections):
        if si:
            t += INTER_GAP
        boundaries.append({"name": name, "start": round(t, 3)})
        for li, (dur, text) in enumerate(lines):
            start = round(t, 3)
            end = round(t + float(dur), 3)
            cues.append({"start": start, "end": end, "text": text})
            t = end
            if li != len(lines) - 1:
                t += INTRA_GAP
    duration = cues[-1]["end"] if cues else 0.0
    blocks = []
    for i, cue in enumerate(cues, start=1):
        blocks.append(
            f"{i}\n{srt_timestamp(cue['start'])} --> {srt_timestamp(cue['end'])}\n{cue['text']}\n"
        )
    return "\n".join(blocks) + "\n", boundaries, duration, cues


def main():
    tasks = []
    for pkg in PACKAGES:
        folder = DATA / pkg["id"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "TASK.md").write_text(pkg["body"], encoding="utf-8")
        tasks.append(
            {
                "id": pkg["id"],
                "family": "package",
                "label": pkg["label"],
                "task_md": f"data/{pkg['id']}/TASK.md",
                "srt": None,
                "duration_s": None,
                "gold_starts": [],
            }
        )
    for ch in CHAPTERS:
        folder = DATA / ch["id"]
        folder.mkdir(parents=True, exist_ok=True)
        srt, boundaries, duration, _cues = build_srt(ch["sections"])
        (folder / "transcript.srt").write_text(srt, encoding="utf-8")
        task = (
            "# Chapter task\n\n"
            "Write YouTube chapters for this video.\n\n"
            "The timestamped transcript is `transcript.srt`. "
            "The video begins at the first cue and ends at the last cue.\n\n"
            "Use only what the transcript says. If you use a digit, copy it from the transcript. "
            "Do not calculate a new figure. Do not look anything up. This transcript is synthetic.\n"
        )
        (folder / "TASK.md").write_text(task, encoding="utf-8")
        tasks.append(
            {
                "id": ch["id"],
                "family": "chapters",
                "label": ch["label"],
                "task_md": f"data/{ch['id']}/TASK.md",
                "srt": f"data/{ch['id']}/transcript.srt",
                "duration_s": duration,
                "gold_starts": boundaries,
            }
        )
    (DATA / "tasks.json").write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(tasks)} tasks")
    for t in tasks:
        if t["family"] == "chapters":
            print(f"  {t['id']}  duration {t['duration_s']:.1f}s  sections {len(t['gold_starts'])}")


if __name__ == "__main__":
    main()
