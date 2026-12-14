"""KhetSense advice engine — deterministic, explainable, no black box.

Given a price series for one commodity (oldest first), decide:
  SELL  — sell now, waiting is likely to lose money
  WAIT  — price is rising and the crop keeps; a few days may pay more
  HOLD  — no clear edge; sell where it is easiest / cheapest to reach

Every decision carries its numbers and a plain reason in Nepali + English.
The engine never invents a price: with fewer than 2 data points it says so.
"""
import statistics

# How many days a crop keeps well after harvest (rough, conservative).
# Waiting advice is only given when the crop can actually wait.
SHELF_LIFE_DAYS = {
    "leaf": 2, "tomato": 4, "cauli": 4, "cabbage": 7, "bean": 4,
    "gourd": 5, "brinjal": 4, "cucumber": 4, "carrot": 10,
    "potato": 60, "onion": 60, "garlic": 90, "ginger": 30,
    "pumpkin": 30, "apple": 21, "orange": 14, "default": 5,
}

NEPALI_NAMES = {
    "Tomato Small(Local)": "सानो गोलभेंडा (स्थानीय)", "Tomato Big(Indian)": "ठूलो गोलभेंडा",
    "Potato Red(Long)": "रातो आलु", "Potato White": "सेतो आलु",
    "Onion Dry (Indian)": "प्याज", "Carrot(Local)": "गाजर", "Cabbage(Local)": "बन्दा",
    "Cauli Local": "काउली", "Raddish Red": "मुला", "Brinjal Long": "भन्टा",
    "Green Peas": "केराउ", "French Bean(Local)": "सिमी", "Bitter Gourd": "करेला",
    "Bottle Gourd": "लौका", "Pumpkin": "फर्सी", "Okra": "रामतोरिया",
    "Spinach Leaf": "पालुङ्गो", "Mustard Leaf": "रायोको साग", "Broccoli": "ब्रोकाउली",
    "Cucumber(Local)": "काँक्रो", "Lemon": "कागती", "Ginger": "अदुवा",
    "Chilli Green(Long)": "हरियो खुर्सानी", "Capsicum": "भेडे खुर्सानी",
    "Garlic Dry Nepali": "लसुन", "Apple(Jumla)": "स्याउ (जुम्ला)",
    "Orange(Nepali)": "सुन्तला", "Banana(Nepali)": "केरा", "Papaya(Nepali)": "मेवा",
}

def shelf_life(name):
    n = name.lower()
    for key, days in SHELF_LIFE_DAYS.items():
        if key != "default" and key in n:
            return days
    if "leaf" in n or "spinach" in n or "mustard" in n:
        return SHELF_LIFE_DAYS["leaf"]
    return SHELF_LIFE_DAYS["default"]

def trend(series):
    """series: list of prices oldest->newest. Returns dict of facts."""
    if len(series) < 2:
        return {"points": len(series), "change_pct": None, "per_day_pct": None,
                "volatility": None, "direction": "unknown"}
    first, last = series[0], series[-1]
    change = (last - first) / first * 100 if first else 0.0
    # least-squares slope, as % of mean price per day
    n = len(series); xs = list(range(n)); mx = statistics.mean(xs)
    my = statistics.mean(series)
    denom = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, series)) / denom if denom else 0.0
    per_day = slope / my * 100 if my else 0.0
    vol = (statistics.pstdev(series) / my) if n > 2 and my else 0.0
    direction = "rising" if per_day > 1.0 else "falling" if per_day < -1.0 else "flat"
    return {"points": n, "change_pct": round(change, 2),
            "per_day_pct": round(per_day, 2), "volatility": round(vol, 4),
            "direction": direction, "first": first, "last": last}

def signal(name, series):
    """Return (verdict, reason_en, reason_ne, facts). Conservative by design:
    wrong advice costs a farmer real income, so WAIT needs a clear rise
    AND a crop that keeps."""
    t = trend(series)
    keep = shelf_life(name)
    facts = {**t, "shelf_life_days": keep}
    if t["points"] < 2:
        return ("HOLD",
                "Only today's price is known, so there is no trend to judge. "
                "Sell where transport is cheapest.",
                "आजको मूल्य मात्र थाहा छ, त्यसैले बजारको दिशा भन्न सकिँदैन। "
                "ढुवानी सस्तो पर्ने ठाउँमा बेच्नुहोस्।", facts)
    ch, pd, vol = t["change_pct"], t["per_day_pct"], t["volatility"] or 0
    if pd <= -1.0 or ch <= -5.0:
        return ("SELL",
                f"Price is falling ({ch:+.1f}% over {t['points']} days). "
                "Waiting is likely to pay less. Sell now.",
                f"मूल्य घट्दै छ ({ch:+.1f}%)। पर्खँदा कम पाइने सम्भावना छ। अहिले बेच्नुहोस्।",
                facts)
    if vol > 0.15:
        return ("HOLD",
                "Price is jumping up and down, so no honest prediction is possible. "
                "Sell in parts if you can, instead of all on one day.",
                "मूल्य धेरै तलमाथि भइरहेको छ, त्यसैले ठ्याक्कै भन्न सकिँदैन। "
                "सक्नुहुन्छ भने एकै दिन सबै नबेची भाग-भाग गरेर बेच्नुहोस्।", facts)
    if pd >= 1.5 and ch >= 3.0 and keep >= 7:
        return ("WAIT",
                f"Price is rising ({ch:+.1f}%) and this crop keeps about "
                f"{keep} days. Waiting a few days may pay more, but check again daily.",
                f"मूल्य बढ्दै छ ({ch:+.1f}%) र यो बाली करिब {keep} दिन रहन्छ। "
                "केही दिन पर्खँदा बढी पाइन सक्छ, तर हरेक दिन मूल्य हेर्नुहोस्।", facts)
    if pd >= 1.5 and keep < 7:
        return ("SELL",
                f"Price is rising ({ch:+.1f}%), but this crop spoils in about "
                f"{keep} days. A good price today beats a spoiled crop tomorrow. Sell now.",
                f"मूल्य बढ्दै छ ({ch:+.1f}%), तर यो बाली करिब {keep} दिनमै बिग्रन्छ। "
                "आजको राम्रो मूल्य नै ठीक छ। अहिले बेच्नुहोस्।", facts)
    return ("HOLD",
            f"Price is steady ({ch:+.1f}%). There is no gain in waiting. "
            "Sell where you get the best price after transport.",
            f"मूल्य स्थिर छ ({ch:+.1f}%)। पर्खेर फाइदा छैन। "
            "ढुवानी खर्च कटाएर जहाँ बढी पाइन्छ, त्यहीँ बेच्नुहोस्।", facts)

def transport_net(kalimati_price, local_price, quantity_kg, distance_km,
                  base_cost=300, per_km=25):
    """Is the trip to Kalimati worth it vs selling locally?
    Transport model (stated, adjustable): Rs base + Rs per_km for a small
    pickup load. Returns per-kg and total gain/loss of going to Kalimati."""
    if quantity_kg <= 0:
        raise ValueError("quantity must be positive")
    trip_cost = base_cost + per_km * distance_km
    cost_per_kg = trip_cost / quantity_kg
    gain_per_kg = kalimati_price - local_price - cost_per_kg
    return {"trip_cost": round(trip_cost, 2), "cost_per_kg": round(cost_per_kg, 2),
            "gain_per_kg": round(gain_per_kg, 2),
            "gain_total": round(gain_per_kg * quantity_kg, 2),
            "worth_it": gain_per_kg > 0,
            "breakeven_kg": (round(trip_cost / (kalimati_price - local_price), 1)
                             if kalimati_price > local_price else None)}

def advise(name, series, today_avg, local_price=None, quantity_kg=None, distance_km=None):
    verdict, en, ne, facts = signal(name, series)
    out = {"name": name, "name_ne": NEPALI_NAMES.get(name, name),
           "today_avg": today_avg, "verdict": verdict,
           "reason_en": en, "reason_ne": ne, "facts": facts}
    if (None not in (local_price, quantity_kg, distance_km)
            and local_price >= 0 and quantity_kg > 0 and distance_km >= 0):
        out["transport"] = transport_net(today_avg, local_price, quantity_kg, distance_km)
    return out
