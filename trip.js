/* ===== Trip data: the only part that changes during the trip =====
   stops[i].photos: [{ src: "photos/<file>.jpg", caption: "..." }]
   current: index of the stop Maayan is in now (null = not left yet)
   counters: things that are not derivable from the stops; updated by hand */
const TRIP = {
  departure: "2026-12-07T16:05:00+02:00",   // Air Europa, TLV
  home: { name: "תל אביב", country: "ישראל", lat: 32.0114, lng: 34.8867 },
  current: 0,
  lastUpdate: "2026-12-09T10:30:00Z",
  stops: [
    { name: "בואנוס איירס", country: "ארגנטינה", lat: -34.6037, lng: -58.3816, from: "2026-12-08", to: "2026-12-15", plan: true,
      photos: [
        { src: "photos/ba-01-tlv.jpg",         caption: "נתב״ג, 7.12 — יוצאים לדרך" },
        { src: "photos/ba-02-taxi.jpg",        caption: "נחתנו! מונית מהשדה עם החבר׳ה" },
        { src: "photos/ba-03-pesos.jpg",       caption: "הדירה בוויה קרספו — ומיליונרים בפסו" },
        { src: "photos/ba-04-obelisco.jpg",    caption: "האובליסקו" },
        { src: "photos/ba-05-boca.jpg",        caption: "מסעדה בסגנון בוקה ג׳וניורס" },
        { src: "photos/ba-06-fuego-lento.jpg", caption: "ארוחת ערב בפואגו לנטו" },
        { src: "photos/ba-07-dinner.jpg",      caption: "פואגו לנטו — לא השאירו כלום" },
        { src: "photos/ba-08-empanadas.jpg",   caption: "אמפנדות" }
      ] },
    { name: "אושוואיה",      country: "ארגנטינה", lat: -54.8019, lng: -68.3030, from: "2026-12-15", to: "2026-12-22", plan: true, photos: [] }
  ],
  counters: { flights: 2, nightBuses: 0, treks: 0, extreme: 0, hostels: 0 },
  links: [
    { label: "מפת הטיול", note: "מסלול ותמונות ב-Polarsteps", href: "https://www.polarsteps.com/mynSHHm/30275289-a-new-adventure?s=d9dd30dc-8c00-41d6-bc0e-a03d3bf57eb5", icon: "map" },
    { label: "אינסטגרם",  note: "", href: "", icon: "camera" },
    /* WhatsApp channel link (whatsapp.com/channel/...): put it in href and the button turns on */
    { label: "עדכונים בוואטסאפ", note: "הצטרפו לערוץ וקבלו כל עדכון", href: "", icon: "chat" }
  ]
};

/* ===== Shared helpers ===== */
const fmtDate = d => new Date(d).toLocaleDateString("he-IL",{day:"numeric",month:"numeric"});
const km = (a,b) => { const r=x=>x*Math.PI/180, R=6371;
  const h=Math.sin(r(b.lat-a.lat)/2)**2+Math.cos(r(a.lat))*Math.cos(r(b.lat))*Math.sin(r(b.lng-a.lng)/2)**2;
  return Math.round(2*R*Math.asin(Math.sqrt(h))); };
const latLabel = p => `${Math.abs(p.lat).toFixed(1)}°${p.lat<0?"S":"N"}`;
const nf = n => n.toLocaleString("he-IL");
const ago = iso => { const m=Math.round((Date.now()-new Date(iso))/60000);
  if(m<1) return "עכשיו"; if(m<60) return `לפני ${m} דק׳`; const h=Math.round(m/60); if(h<24) return `לפני ${h} שע׳`; return `לפני ${Math.round(h/24)} ימים`; };
const esc = s => String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
/* stops already reached (up to and including the current one) */
const visited = () => TRIP.current==null ? [] : TRIP.stops.slice(0, TRIP.current+1);
const stopState = i => i===TRIP.current ? "now" : (TRIP.current!=null && i<TRIP.current ? "done" : "plan");
