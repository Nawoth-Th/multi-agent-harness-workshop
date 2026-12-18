// Kochchi Desk API: the workshop's mock railway backend, served over HTTP.
// A Railway Function (Bun + Hono) at https://kochchi-api-production.up.railway.app
// Same data and logic as src/support_desk/backend.py, which the tools fall back to offline.
// Every notebook sends its own X-Session-Id and gets its own copy of the
// bookings. All data is made up: no real trains, fares or passengers.
import { Hono } from "hono@4";

type Booking = Record<string, unknown> & { status: string; fare_lkr: number };
type Train = { train_no: string; name: string; stops: Record<string, string>; fares_lkr: Record<string, number> };

const TRAINS: Train[] = [
  {
    "train_no": "1005",
    "name": "Podi Menike",
    "stops": {
      "Colombo Fort": "05:55",
      "Peradeniya": "08:40",
      "Kandy": "09:05",
      "Nanu Oya": "12:35",
      "Ella": "15:10",
      "Badulla": "16:20"
    },
    "fares_lkr": {
      "observation": 3000,
      "second": 1500,
      "third": 800
    }
  },
  {
    "train_no": "1015",
    "name": "Udarata Menike",
    "stops": {
      "Colombo Fort": "08:30",
      "Peradeniya": "11:10",
      "Nanu Oya": "14:20",
      "Ella": "16:55",
      "Badulla": "18:00"
    },
    "fares_lkr": {
      "observation": 3000,
      "second": 1500,
      "third": 800
    }
  },
  {
    "train_no": "1009",
    "name": "Intercity Express",
    "stops": {
      "Colombo Fort": "15:35",
      "Peradeniya": "17:50",
      "Kandy": "18:05"
    },
    "fares_lkr": {
      "first": 2000,
      "second": 1000
    }
  },
  {
    "train_no": "1046",
    "name": "Hill Country Express",
    "stops": {
      "Kandy": "11:10",
      "Peradeniya": "11:25",
      "Nanu Oya": "14:40",
      "Ella": "17:05",
      "Badulla": "18:10"
    },
    "fares_lkr": {
      "observation": 2500,
      "second": 1200,
      "third": 600
    }
  },
  {
    "train_no": "8050",
    "name": "Galu Kumari",
    "stops": {
      "Colombo Fort": "16:10",
      "Mount Lavinia": "16:35",
      "Aluthgama": "17:45",
      "Hikkaduwa": "18:40",
      "Galle": "19:15",
      "Matara": "20:20"
    },
    "fares_lkr": {
      "second": 700,
      "third": 400
    }
  },
  {
    "train_no": "4017",
    "name": "Yal Devi",
    "stops": {
      "Colombo Fort": "05:45",
      "Polgahawela": "07:05",
      "Anuradhapura": "09:40",
      "Vavuniya": "10:45",
      "Kilinochchi": "12:00",
      "Jaffna": "12:50"
    },
    "fares_lkr": {
      "first": 3200,
      "second": 1800,
      "third": 1000
    }
  }
];
const STARTING_BOOKINGS: Record<string, Booking> = {
  "KD1001": {
    "passenger": "Nimal Perera",
    "train": "1005 Podi Menike",
    "from": "Kandy",
    "to": "Ella",
    "date": "2026-12-20",
    "class": "observation",
    "seat": "OBS-14",
    "fare_lkr": 3000,
    "status": "confirmed"
  },
  "KD1002": {
    "passenger": "Ayesha Fernando",
    "train": "1015 Udarata Menike",
    "from": "Colombo Fort",
    "to": "Ella",
    "date": "2026-12-22",
    "class": "second",
    "seat": "2B-31",
    "fare_lkr": 1500,
    "status": "confirmed"
  },
  "KD1003": {
    "passenger": "Kasun Silva",
    "train": "4017 Yal Devi",
    "from": "Colombo Fort",
    "to": "Jaffna",
    "date": "2026-12-18",
    "class": "first",
    "seat": "1A-07",
    "fare_lkr": 3200,
    "status": "cancelled"
  },
  "KD1004": {
    "passenger": "Tharushi Jayasinghe",
    "train": "8050 Galu Kumari",
    "from": "Colombo Fort",
    "to": "Galle",
    "date": "2026-12-24",
    "class": "second",
    "seat": "2C-12",
    "fare_lkr": 700,
    "status": "confirmed"
  },
  "KD1005": {
    "passenger": "Dilan Herath",
    "train": "1046 Hill Country Express",
    "from": "Kandy",
    "to": "Badulla",
    "date": "2026-12-27",
    "class": "third",
    "seat": null,
    "fare_lkr": 600,
    "status": "waitlisted"
  }
};

const MAX_SESSIONS = 5000; // oldest sessions are dropped first
const sessions = new Map<string, Record<string, Booking>>();

function bookingsFor(sessionId: string): Record<string, Booking> {
  let bookings = sessions.get(sessionId);
  if (bookings) sessions.delete(sessionId); // re-insert to mark as recently used
  else bookings = structuredClone(STARTING_BOOKINGS);
  sessions.set(sessionId, bookings);
  while (sessions.size > MAX_SESSIONS) sessions.delete(sessions.keys().next().value!);
  return bookings;
}

function findBooking(bookings: Record<string, Booking>, bookingId: string) {
  const key = bookingId.trim().toUpperCase();
  if (!(key in bookings)) return { error: `No booking found with ID ${bookingId}.` };
  return { booking_id: key, ...bookings[key] };
}

function findTrains(origin: string, destination: string, travelClass = "") {
  const stations = new Map<string, string>();
  for (const t of TRAINS) for (const stop of Object.keys(t.stops)) stations.set(stop.toLowerCase(), stop);
  for (const name of [origin, destination]) {
    if (!stations.has(name.trim().toLowerCase())) {
      const known = [...new Set(stations.values())].sort();
      return { error: `Unknown station ${name}. Known stations: [${known.map((s) => `'${s}'`).join(", ")}]` };
    }
  }
  const start = stations.get(origin.trim().toLowerCase())!;
  const end = stations.get(destination.trim().toLowerCase())!;
  const wanted = travelClass.trim().toLowerCase();
  const trains = [];
  for (const t of TRAINS) {
    const stops = Object.keys(t.stops);
    // Direct means both stations are on this train, in the right order.
    if (stops.includes(start) && stops.includes(end) && stops.indexOf(start) < stops.indexOf(end)) {
      const fares = Object.fromEntries(Object.entries(t.fares_lkr).filter(([c]) => !wanted || c === wanted));
      if (Object.keys(fares).length) {
        trains.push({ train: `${t.train_no} ${t.name}`, departs: t.stops[start], arrives: t.stops[end], fares_lkr: fares });
      }
    }
  }
  return { origin: start, destination: end, trains };
}

function cancel(bookings: Record<string, Booking>, bookingId: string, reason: string) {
  const key = bookingId.trim().toUpperCase();
  if (!(key in bookings)) return { error: `No booking found with ID ${bookingId}.` };
  if (bookings[key].status === "cancelled") return { error: `Booking ${key} is already cancelled.` };
  bookings[key].status = "cancelled";
  return { booking_id: key, status: "cancelled", refund_lkr: bookings[key].fare_lkr, reason };
}

// The backend's answer, with an HTTP status that matches it.
function reply(c: any, result: Record<string, unknown>) {
  const error = String(result.error ?? "");
  const status = error.startsWith("No booking") ? 404 : error.includes("already") ? 409 : error ? 400 : 200;
  return c.json(result, status);
}

const session = (c: any) => c.req.header("x-session-id") || "public";
const app = new Hono();

app.get("/", (c) => c.json({
  service: "Kochchi Desk API",
  note: "Mock data for the DevFest Sri Lanka harness workshop. All data is made up.",
  endpoints: ["GET /trains?origin=&destination=&travel_class=", "GET /bookings/{id}",
              "POST /bookings/{id}/cancel {reason}", "POST /reset", "GET /health"],
}));
app.get("/health", (c) => c.json({ status: "ok" }));
app.get("/trains", (c) => {
  const { origin = "", destination = "", travel_class = "" } = c.req.query();
  return reply(c, findTrains(origin, destination, travel_class));
});
app.get("/bookings/:id", (c) => reply(c, findBooking(bookingsFor(session(c)), c.req.param("id"))));
app.post("/bookings/:id/cancel", async (c) => {
  const body = await c.req.json().catch(() => ({}));
  return reply(c, cancel(bookingsFor(session(c)), c.req.param("id"), String(body.reason ?? "")));
});
app.post("/reset", (c) => {
  sessions.set(session(c), structuredClone(STARTING_BOOKINGS));
  return c.json({ status: "reset" });
});

export default { port: Number(Bun.env.PORT ?? 3000), fetch: app.fetch };
