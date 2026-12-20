import type { UnitStatusItem } from '../types/api';

interface UkRouteSvgProps {
  units: UnitStatusItem[];
  selectedUnitId: number | null;
  onSelectUnit: (unitId: number) => void;
}

interface StopPoint {
  x: number;
  y: number;
  labelSide: 'left' | 'right';
}

const PRESET_POINTS: StopPoint[] = [
  { x: 115, y: 78, labelSide: 'right' },
  { x: 285, y: 178, labelSide: 'left' },
  { x: 125, y: 286, labelSide: 'right' },
  { x: 295, y: 392, labelSide: 'left' },
  { x: 120, y: 498, labelSide: 'right' },
  { x: 285, y: 598, labelSide: 'left' },
  { x: 200, y: 690, labelSide: 'right' },
];

function getStopPoint(index: number): StopPoint {
  if (index < PRESET_POINTS.length) {
    return PRESET_POINTS[index];
  }
  const extraIndex = index - PRESET_POINTS.length;
  const isEven = extraIndex % 2 === 0;
  return {
    x: isEven ? 125 : 285,
    y: 780 + extraIndex * 102,
    labelSide: isEven ? 'right' : 'left',
  };
}

function buildRoutePath(points: StopPoint[], upToIndex: number): string {
  if (points.length === 0) return '';
  const limit = Math.min(upToIndex, points.length - 1);
  let d = `M${points[0].x},${points[0].y}`;
  for (let i = 1; i <= limit; i += 1) {
    const prev = points[i - 1];
    const curr = points[i];
    const midY = (prev.y + curr.y) / 2;
    d += ` C${prev.x},${midY} ${curr.x},${midY} ${curr.x},${curr.y}`;
  }
  return d;
}

function CartoonTree({ x, y, scale = 1 }: { x: number; y: number; scale?: number }) {
  return (
    <g transform={`translate(${x}, ${y}) scale(${scale})`} strokeLinecap="round" strokeLinejoin="round">
      <ellipse cx="0" cy="11" rx="9" ry="3.2" fill="rgba(24,34,51,0.14)" />
      <rect x="-3" y="0" width="6" height="11" rx="1.5" fill="#7B4E2D" stroke="#182233" strokeWidth="1.8" />
      <circle cx="0" cy="-7" r="12" fill="#3A732E" stroke="#182233" strokeWidth="2" />
      <circle cx="-1" cy="-9" r="9.5" fill="#529940" />
      <circle cx="-4" cy="-12" r="5" fill="#7AC25E" />
    </g>
  );
}

export function UkRouteSvg({ units, selectedUnitId, onSelectUnit }: UkRouteSvgProps) {
  const points = units.map((_, idx) => getStopPoint(idx));
  const lastPoint = points[points.length - 1];
  const svgHeight = Math.max(740, lastPoint ? lastPoint.y + 60 : 740);

  const selectedIdx = Math.max(
    0,
    units.findIndex((u) => u.unit_id === selectedUnitId),
  );
  const activePoint = points[selectedIdx] ?? { x: 200, y: 120, labelSide: 'right' };

  const fullPath = buildRoutePath(points, points.length - 1);
  const progressPath = buildRoutePath(points, selectedIdx);

  return (
    <svg
      viewBox={`0 0 420 ${svgHeight}`}
      className="w-full h-auto select-none block"
      role="img"
      aria-label="İngiltere Otobüs Güzergâh Haritası"
    >
      <defs>
        <pattern id="v3-paper-dots" width="22" height="22" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1" fill="var(--map-grid)" />
        </pattern>
      </defs>

      <rect x="0" y="0" width="420" height={svgHeight} rx="6" fill="var(--bg-paper)" />
      <rect x="0" y="0" width="420" height={svgHeight} rx="6" fill="url(#v3-paper-dots)" />

      <g className="map-decor">
        {/* Katmanlı Cartoon İngiliz Tepeleri */}
        {/* Sol Üst Kır Tepesi */}
        <path d="M4,158 Q68,104 148,144 T182,232 Q95,256 6,225 Z" fill="#84B55B" opacity="0.6" />
        <path d="M12,175 Q78,128 142,162 T164,230 Q86,248 12,218 Z" fill="#A7D37B" opacity="0.72" />
        <path d="M24,162 Q78,132 134,160" fill="none" stroke="#C3E49B" strokeWidth="4" strokeLinecap="round" opacity="0.75" />

        {/* Sağ Orta-Alt Park Tepesi */}
        <path d="M250,445 Q340,398 412,448 T392,556 Q312,578 248,522 Z" fill="#84B55B" opacity="0.58" />
        <path d="M262,462 Q342,422 404,466 T384,552 Q314,568 262,518 Z" fill="#A7D37B" opacity="0.72" />
        <path d="M276,456 Q338,428 394,462" fill="none" stroke="#C3E49B" strokeWidth="4" strokeLinecap="round" opacity="0.75" />

        {/* Alt Köşe Kır Tepeleri */}
        <path d="M6,650 Q62,616 122,652 T112,724 Q48,732 6,710 Z" fill="#A7D37B" opacity="0.65" />
        <path d="M292,638 Q352,608 412,642 T406,722 Q342,732 292,704 Z" fill="#A7D37B" opacity="0.65" />

        {/* Dolgun Cartoon Ağaçlar */}
        <CartoonTree x={84} y={132} scale={0.92} />
        <CartoonTree x={106} y={232} scale={1.02} />
        <CartoonTree x={274} y={462} scale={0.95} />
        <CartoonTree x={392} y={432} scale={0.86} />
        <CartoonTree x={42} y={672} scale={1.05} />
        <CartoonTree x={380} y={682} scale={0.96} />

        {/* Ekstra Duraklar İçin Alt Ağaçlar */}
        {svgHeight > 740 && (
          <g>
            <CartoonTree x={46} y={760} scale={1.0} />
            <CartoonTree x={368} y={782} scale={0.95} />
          </g>
        )}

        {/* Canlı Thames Nehri Kıvrımı */}
        <path
          d="M-15,342 C95,315 165,365 255,332 C330,305 385,328 435,310"
          fill="none"
          stroke="#182233"
          strokeOpacity="0.22"
          strokeWidth="26"
          strokeLinecap="round"
        />
        <path
          d="M-15,342 C95,315 165,365 255,332 C330,305 385,328 435,310"
          fill="none"
          stroke="#5CA4D6"
          strokeWidth="23"
          strokeLinecap="round"
        />
        <path
          d="M-15,340 C95,313 165,363 255,330 C330,303 385,326 435,308"
          fill="none"
          stroke="#94CBEB"
          strokeWidth="10"
          strokeLinecap="round"
        />
        <path
          d="M-15,342 C95,315 165,365 255,332 C330,305 385,328 435,310"
          fill="none"
          stroke="#FFFFFF"
          strokeOpacity="0.85"
          strokeWidth="2"
          strokeDasharray="8 14"
          strokeLinecap="round"
        />

        {/* Pofuduk Cartoon Bulutlar */}
        <g transform="translate(178, 16)" strokeLinecap="round" strokeLinejoin="round">
          <path
            d="M12,26 H52 C59,26 64,21 64,15 C64,9.5 59.5,5 54,5 C52,5 50,5.6 48.5,6.6 C46.2,2.6 41.8,0 36.8,0 C29.8,0 24,5 23,11.6 C21.5,10.8 19.8,10.3 18,10.3 C11.8,10.3 7,15 7,20.8 C7,23.8 9.2,26 12,26 Z"
            fill="#DCE8F0"
            stroke="#182233"
            strokeWidth="2"
          />
          <path
            d="M12,22 H52 C57.5,22 61.5,18.2 61.8,13.5 C60.5,8.6 56.8,5 54,5 C52,5 50,5.6 48.5,6.6 C46.2,2.6 41.8,0 36.8,0 C29.8,0 24,5 23,11.6 C21.5,10.8 19.8,10.3 18,10.3 C12.4,10.3 8,14.3 7.6,19.4 C8.6,21 10.2,22 12,22 Z"
            fill="#FFFFFF"
          />
        </g>
        <g transform="translate(20, 24)" strokeLinecap="round" strokeLinejoin="round">
          <path
            d="M10,22 H44 C50,22 54,18 54,13 C54,8 50,4 45,4 C43.2,4 41.6,4.5 40.3,5.4 C38.2,2 34.4,0 30,0 C24,0 19,4.2 18.2,9.8 C16.9,9.1 15.4,8.7 13.8,8.7 C8.6,8.7 4.5,12.7 4.5,17.6 C4.5,20.2 7,22 10,22 Z"
            fill="#DCE8F0"
            stroke="#182233"
            strokeWidth="2"
          />
          <path
            d="M10,18.5 H44 C48.8,18.5 52,15.5 52.3,11.6 C51.2,7.3 48,4 45,4 C43.2,4 41.6,4.5 40.3,5.4 C38.2,2 34.4,0 30,0 C24,0 19,4.2 18.2,9.8 C16.9,9.1 15.4,8.7 13.8,8.7 C9.1,8.7 5.5,12 5.1,16.4 C6,17.7 7.8,18.5 10,18.5 Z"
            fill="#FFFFFF"
          />
        </g>

        {/* Tombul Cartoon Pusula */}
        <g transform="translate(340, 18)">
          <ellipse cx="22" cy="40" rx="16" ry="4" fill="rgba(24,34,51,0.16)" />
          <circle cx="22" cy="22" r="18" fill="#D8A636" stroke="#182233" strokeWidth="2" />
          <circle cx="22" cy="22" r="14" fill="#FFF8E6" stroke="#182233" strokeWidth="1.4" />
          <path d="M22,9 V35 M9,22 H35" stroke="#182233" strokeOpacity="0.25" strokeWidth="1.2" />
          <polygon points="22,8 26.5,22 22,19.5 17.5,22" fill="#E0242B" stroke="#182233" strokeWidth="1.2" strokeLinejoin="round" />
          <polygon points="22,36 26.5,22 22,24.5 17.5,22" fill="#182233" stroke="#182233" strokeWidth="1.2" strokeLinejoin="round" />
          <circle cx="22" cy="22" r="2.6" fill="#FFF8E6" stroke="#182233" strokeWidth="1.2" />
          <text x="22" y="54" textAnchor="middle" fill="var(--ink)" fontSize="12" fontWeight="700" fontFamily="SF Mono, monospace">
            N
          </text>
        </g>

        {/* Dev Kırmızı Telefon Kulübesi */}
        <g transform="translate(348, 114)" strokeLinecap="round" strokeLinejoin="round">
          <ellipse cx="14" cy="52" rx="16" ry="4" fill="rgba(24,34,51,0.16)" />
          {/* Kubbe */}
          <path d="M2,11 Q14,1 26,11 Z" fill="#AD161C" stroke="#182233" strokeWidth="2" />
          <circle cx="14" cy="3" r="2.5" fill="#E5B83B" stroke="#182233" strokeWidth="1.4" />
          {/* Ana Gövde */}
          <rect x="1" y="10" width="26" height="40" rx="3" fill="#E0242B" stroke="#182233" strokeWidth="2" />
          {/* Sağ Gölge Şeridi */}
          <rect x="20" y="11" width="6" height="38" rx="1" fill="#AD161C" />
          {/* TELEPHONE Bandı */}
          <rect x="3.5" y="12.5" width="21" height="5" rx="1" fill="#182233" />
          <line x1="6" y1="15" x2="22" y2="15" stroke="#FFF8E6" strokeWidth="1.2" strokeDasharray="2 2" />
          {/* Cam Paneller */}
          <rect x="4.5" y="19.5" width="19" height="25" rx="1.5" fill="#FFF8E6" stroke="#182233" strokeWidth="1.5" />
          <line x1="10.8" y1="19.5" x2="10.8" y2="44.5" stroke="#AD161C" strokeWidth="1.5" />
          <line x1="17.2" y1="19.5" x2="17.2" y2="44.5" stroke="#AD161C" strokeWidth="1.5" />
          <line x1="4.5" y1="27.8" x2="23.5" y2="27.8" stroke="#AD161C" strokeWidth="1.5" />
          <line x1="4.5" y1="36.2" x2="23.5" y2="36.2" stroke="#AD161C" strokeWidth="1.5" />
          {/* Cam Parıltısı */}
          <line x1="6.5" y1="22" x2="9.5" y2="25" stroke="#FFFFFF" strokeWidth="1.6" />
          <line x1="6.5" y1="30" x2="9.5" y2="33" stroke="#FFFFFF" strokeWidth="1.6" />
        </g>

        {/* Dev Tombul Big Ben (Orantısız Büyük Saat Kadranlı) */}
        <g transform="translate(10, 120)" strokeLinecap="round" strokeLinejoin="round">
          <ellipse cx="32" cy="126" rx="26" ry="5.5" fill="rgba(24,34,51,0.18)" />
          {/* Taban */}
          <rect x="12" y="114" width="40" height="12" rx="2" fill="#C49245" stroke="#182233" strokeWidth="2" />
          {/* Kule Gövdesi */}
          <rect x="16" y="64" width="32" height="52" fill="#E4B86A" stroke="#182233" strokeWidth="2" />
          <rect x="38" y="65" width="9" height="50" fill="#C49245" />
          {/* Dikey Pencere Oyukları */}
          <rect x="20" y="76" width="4.5" height="32" rx="2" fill="#9E7332" stroke="#182233" strokeWidth="1.2" />
          <rect x="28.5" y="76" width="4.5" height="32" rx="2" fill="#9E7332" stroke="#182233" strokeWidth="1.2" />
          <rect x="37" y="76" width="4.5" height="32" rx="2" fill="#9E7332" stroke="#182233" strokeWidth="1.2" />
          {/* Çatı */}
          <polygon points="11,40 32,8 53,40" fill="#2E6B58" stroke="#182233" strokeWidth="2" />
          <polygon points="15,38 32,12 28,38" fill="#448E77" />
          <line x1="32" y1="1" x2="32" y2="8" stroke="#182233" strokeWidth="2.4" />
          <circle cx="32" cy="6" r="3" fill="#E5B83B" stroke="#182233" strokeWidth="1.5" />
          {/* Saat Kutusu */}
          <rect x="11" y="40" width="42" height="28" rx="4" fill="#D8A755" stroke="#182233" strokeWidth="2" />
          {/* Abartılı Büyük Saat Kadranı (Kuleyi taşan karikatür oran) */}
          <circle cx="32" cy="54" r="16" fill="#E5B83B" stroke="#182233" strokeWidth="2" />
          <circle cx="32" cy="54" r="12.5" fill="#FFF8E6" stroke="#182233" strokeWidth="1.4" />
          {/* Saat İşaretleri */}
          <line x1="32" y1="43.5" x2="32" y2="45.5" stroke="#182233" strokeWidth="1.5" />
          <line x1="32" y1="62.5" x2="32" y2="64.5" stroke="#182233" strokeWidth="1.5" />
          <line x1="21.5" y1="54" x2="23.5" y2="54" stroke="#182233" strokeWidth="1.5" />
          <line x1="40.5" y1="54" x2="42.5" y2="54" stroke="#182233" strokeWidth="1.5" />
          {/* Akrep & Yelkovan */}
          <path d="M32,46.5 V54 H38" fill="none" stroke="#182233" strokeWidth="2.4" />
          <circle cx="32" cy="54" r="2" fill="#E0242B" />
          <text x="32" y="142" textAnchor="middle" fill="var(--ink)" fontSize="12" fontWeight="700" fontFamily="SF Mono, monospace">
            LONDON
          </text>
        </g>

        {/* Masalsı Dolgun Tower Bridge */}
        <g transform="translate(278, 224)" strokeLinecap="round" strokeLinejoin="round">
          {/* Su Zemin Şeridi */}
          <rect x="-4" y="60" width="126" height="11" rx="5.5" fill="#5CA4D6" stroke="#182233" strokeWidth="1.8" />
          <path d="M4,65.5 H32 M44,65.5 H78 M90,65.5 H114" stroke="#FFFFFF" strokeWidth="1.8" />
          {/* Sol ve Sağ Asma Kablolar */}
          <path d="M4,56 Q14,34 22,26" fill="none" stroke="#397EC2" strokeWidth="2.8" />
          <path d="M114,56 Q104,34 96,26" fill="none" stroke="#397EC2" strokeWidth="2.8" />
          {/* Üst Yaya Geçidi */}
          <rect x="38" y="25" width="42" height="7" rx="1.5" fill="#397EC2" stroke="#182233" strokeWidth="1.8" />
          <line x1="40" y1="28.5" x2="78" y2="28.5" stroke="#FFFFFF" strokeWidth="1.2" strokeDasharray="3 3" />
          {/* Sol Kule */}
          <rect x="20" y="18" width="20" height="44" rx="2" fill="#E6D6AE" stroke="#182233" strokeWidth="2" />
          <rect x="34" y="19" width="5" height="42" fill="#C7B385" />
          <polygon points="18,18 30,2 42,18" fill="#4A6073" stroke="#182233" strokeWidth="2" />
          <line x1="30" y1="-4" x2="30" y2="2" stroke="#182233" strokeWidth="1.6" />
          <polygon points="30,-4 37,-1.5 30,1" fill="#E0242B" />
          <rect x="26" y="31" width="7" height="10" rx="3.5" fill="#4A6073" stroke="#182233" strokeWidth="1.2" />
          {/* Sağ Kule */}
          <rect x="78" y="18" width="20" height="44" rx="2" fill="#E6D6AE" stroke="#182233" strokeWidth="2" />
          <rect x="92" y="19" width="5" height="42" fill="#C7B385" />
          <polygon points="76,18 88,2 100,18" fill="#4A6073" stroke="#182233" strokeWidth="2" />
          <line x1="88" y1="-4" x2="88" y2="2" stroke="#182233" strokeWidth="1.6" />
          <polygon points="88,-4 95,-1.5 88,1" fill="#E0242B" />
          <rect x="85" y="31" width="7" height="10" rx="3.5" fill="#4A6073" stroke="#182233" strokeWidth="1.2" />
          {/* Alt Köprü Yolu */}
          <rect x="2" y="54" width="114" height="7" rx="2" fill="#397EC2" stroke="#182233" strokeWidth="1.8" />
          <line x1="6" y1="57.5" x2="112" y2="57.5" stroke="#FFFFFF" strokeWidth="1.3" strokeDasharray="4 4" />
          <text x="59" y="86" textAnchor="middle" fill="var(--ink)" fontSize="12" fontWeight="700" fontFamily="SF Mono, monospace">
            THAMES
          </text>
        </g>

        {/* Abartılı Tombul Stonehenge */}
        <g transform="translate(8, 354)" strokeLinecap="round" strokeLinejoin="round">
          {/* Çimen Tepeciği */}
          <path d="M-2,58 Q48,44 98,58 Z" fill="#77B552" stroke="#182233" strokeWidth="2" />
          {/* Sol İkili Taşlar */}
          <g transform="rotate(-3, 18, 42)">
            <rect x="10" y="20" width="12" height="34" rx="3" fill="#9FA49B" stroke="#182233" strokeWidth="2" />
            <rect x="17" y="21" width="4" height="32" rx="1" fill="#72776E" />
          </g>
          <g transform="rotate(2, 39, 42)">
            <rect x="33" y="20" width="12" height="34" rx="3" fill="#9FA49B" stroke="#182233" strokeWidth="2" />
            <rect x="40" y="21" width="4" height="32" rx="1" fill="#72776E" />
          </g>
          {/* Sol Üst Lento */}
          <rect x="5" y="12" width="45" height="10" rx="3.5" fill="#B2B7AE" stroke="#182233" strokeWidth="2" />
          <line x1="9" y1="15" x2="45" y2="15" stroke="#CBD0C7" strokeWidth="2" />

          {/* Sağ İkili Taşlar */}
          <rect x="56" y="26" width="10" height="28" rx="2.5" fill="#9FA49B" stroke="#182233" strokeWidth="2" />
          <rect x="62" y="27" width="3" height="26" fill="#72776E" />
          <rect x="76" y="24" width="10" height="30" rx="2.5" fill="#9FA49B" stroke="#182233" strokeWidth="2" />
          <rect x="82" y="25" width="3" height="28" fill="#72776E" />
          {/* Sağ Üst Lento */}
          <rect x="52" y="17" width="38" height="9" rx="3" fill="#B2B7AE" stroke="#182233" strokeWidth="2" />
          <line x1="56" y1="19.5" x2="86" y2="19.5" stroke="#CBD0C7" strokeWidth="1.8" />
          <text x="48" y="75" textAnchor="middle" fill="var(--ink)" fontSize="12" fontWeight="700" fontFamily="SF Mono, monospace">
            OXFORD
          </text>
        </g>

        {/* Büyük Neşeli London Eye */}
        <g transform="translate(298, 434)" strokeLinecap="round" strokeLinejoin="round">
          <ellipse cx="44" cy="84" rx="26" ry="5" fill="rgba(24,34,51,0.16)" />
          {/* Destek Ayakları */}
          <path d="M26,84 L44,42 L62,84" fill="none" stroke="#6E7D8B" strokeWidth="4.5" />
          <path d="M26,84 L44,42 L62,84" fill="none" stroke="#182233" strokeWidth="1.6" />
          {/* Dış Çember ve Teller */}
          <circle cx="44" cy="42" r="32" fill="#E8EEF2" fillOpacity="0.35" stroke="#182233" strokeWidth="4.2" />
          <circle cx="44" cy="42" r="32" fill="none" stroke="#D2DCE4" strokeWidth="2" />
          <line x1="44" y1="10" x2="44" y2="74" stroke="#8F9DA8" strokeWidth="1.6" />
          <line x1="12" y1="42" x2="76" y2="42" stroke="#8F9DA8" strokeWidth="1.6" />
          <line x1="21.4" y1="19.4" x2="66.6" y2="64.6" stroke="#8F9DA8" strokeWidth="1.6" />
          <line x1="66.6" y1="19.4" x2="21.4" y2="64.6" stroke="#8F9DA8" strokeWidth="1.6" />
          {/* Göbek */}
          <circle cx="44" cy="42" r="6.5" fill="#E0242B" stroke="#182233" strokeWidth="2" />
          <circle cx="44" cy="42" r="2.3" fill="#FFF8E6" />
          {/* 8 Tombul Kapsül */}
          {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => {
            const rad = (deg * Math.PI) / 180;
            const cx = 44 + Math.cos(rad) * 32;
            const cy = 42 + Math.sin(rad) * 32;
            return (
              <g key={deg} transform={`translate(${cx}, ${cy})`}>
                <ellipse cx="0" cy="0" rx="5.2" ry="3.6" fill="#3E82C4" stroke="#182233" strokeWidth="1.5" />
                <circle cx="-1.5" cy="-1" r="1.1" fill="#FFFFFF" opacity="0.85" />
              </g>
            );
          })}
        </g>

        {/* Dolgun İngiliz Tuğla Evleri (Sol Alt) */}
        <g transform="translate(12, 546)" strokeLinecap="round" strokeLinejoin="round">
          <ellipse cx="42" cy="44" rx="44" ry="4.5" fill="rgba(24,34,51,0.16)" />
          {/* Minik Baca Dumanı */}
          <circle cx="19" cy="-4" r="3" fill="#FFFFFF" stroke="#182233" strokeOpacity="0.4" strokeWidth="1" />
          <circle cx="24" cy="-9" r="4" fill="#FFFFFF" stroke="#182233" strokeOpacity="0.35" strokeWidth="1" />
          {[
            { x: 0, door: '#D9262E', wall: '#C86D4E' },
            { x: 28, door: '#2463A6', wall: '#D68952' },
            { x: 56, door: '#227C5E', wall: '#C86D4E' },
          ].map((house, idx) => (
            <g key={`cartoon-house-${idx}`} transform={`translate(${house.x}, 0)`}>
              {/* Baca */}
              <rect x="16" y="0" width="5" height="9" fill="#8C432B" stroke="#182233" strokeWidth="1.4" />
              {/* Çatı */}
              <polygon points="-1,13 14,2 29,13" fill="#4E3F38" stroke="#182233" strokeWidth="1.8" />
              {/* Duvar */}
              <rect x="0" y="13" width="28" height="30" rx="1" fill={house.wall} stroke="#182233" strokeWidth="1.8" />
              <rect x="22" y="14" width="5" height="28" fill="rgba(24,34,51,0.12)" />
              {/* Sıcak Sarı Pencereler */}
              <rect x="4.5" y="17.5" width="6.5" height="6.5" rx="1" fill="#FFE680" stroke="#182233" strokeWidth="1.3" />
              <rect x="17" y="17.5" width="6.5" height="6.5" rx="1" fill="#FFE680" stroke="#182233" strokeWidth="1.3" />
              {/* Renkli Kapı */}
              <rect x="10.5" y="28" width="7" height="15" rx="1.5" fill={house.door} stroke="#182233" strokeWidth="1.4" />
              <circle cx="15.8" cy="36" r="0.9" fill="#FFE680" />
            </g>
          ))}
        </g>

        {/* Kırmızı Kraliyet Posta Kutusu (Sağ Alt) */}
        <g transform="translate(348, 578)" strokeLinecap="round" strokeLinejoin="round">
          <ellipse cx="14" cy="40" rx="13" ry="3.8" fill="rgba(24,34,51,0.18)" />
          <rect x="4" y="10" width="20" height="29" rx="3" fill="#D9262E" stroke="#182233" strokeWidth="2" />
          <rect x="18" y="11" width="5" height="27" fill="#A6151C" />
          <path d="M2,11 Q14,3 26,11 Z" fill="#182233" stroke="#182233" strokeWidth="1.8" />
          <rect x="7.5" y="16" width="13" height="3.2" rx="1" fill="#182233" />
          <rect x="9" y="23" width="10" height="8" rx="1.2" fill="#FFF8E6" stroke="#182233" strokeWidth="1.2" />
          <rect x="2" y="36" width="24" height="4" rx="1.5" fill="#182233" />
        </g>
      </g>

      {/* Ana Rota (Kesikli) */}
      {fullPath && (
        <path
          d={fullPath}
          fill="none"
          stroke="var(--line-strong)"
          strokeWidth="4.5"
          strokeDasharray="7 7"
          strokeLinecap="round"
        />
      )}

      {/* Geçilen Rota */}
      {progressPath && (
        <path d={progressPath} fill="none" stroke="var(--park)" strokeWidth="5.5" strokeLinecap="round" />
      )}

      {/* Durak Düğümleri */}
      {units.map((unit, idx) => {
        const pt = points[idx];
        const isSelected = unit.unit_id === selectedUnitId;
        const isPassed = unit.progress.total > 0 && unit.progress.seen >= unit.progress.total;
        const fill = isSelected
          ? 'var(--accent)'
          : isPassed
            ? 'var(--park)'
            : 'var(--bg-surface)';
        const stroke = isSelected
          ? 'var(--ink)'
          : isPassed
            ? 'var(--park)'
            : 'var(--line-strong)';
        const textFill = isSelected || isPassed ? '#FFFFFF' : 'var(--ink)';
        const boxWidth = 124;
        const rawBoxX = pt.labelSide === 'right' ? 22 : -(boxWidth + 22);
        const boxX = Math.max(8 - pt.x, Math.min(412 - pt.x - boxWidth, rawBoxX));
        const radius = isSelected ? 18 : 15;
        const stopNum = String(unit.order_number).padStart(2, '0');
        const shortName = unit.name.length > 10 ? `${unit.name.slice(0, 9)}…` : unit.name;

        return (
          <g
            key={unit.unit_id}
            className="stop-node"
            transform={`translate(${pt.x}, ${pt.y})`}
            onClick={() => onSelectUnit(unit.unit_id)}
          >
            <circle
              className="stop-ring"
              cx="0"
              cy="0"
              r={radius}
              fill={fill}
              stroke={stroke}
              strokeWidth="2.5"
              opacity={unit.is_locked ? 0.65 : 1}
            />
            <text
              x="0"
              y="4"
              textAnchor="middle"
              fill={textFill}
              fontSize="12"
              fontWeight="700"
              fontFamily="SF Mono, monospace"
            >
              {unit.is_locked ? '🔒' : stopNum}
            </text>
            <rect
              x={boxX}
              y="-14"
              width={boxWidth}
              height="28"
              rx="5"
              fill="var(--bg-surface)"
              stroke={isSelected ? 'var(--accent)' : 'var(--line)'}
              strokeWidth={isSelected ? '1.5' : '1'}
            />
            <text x={boxX + boxWidth / 2} y="4" textAnchor="middle" fill="var(--ink)" fontSize="11.5" fontWeight="600">
              {shortName} · {unit.progress.seen}/{unit.progress.total}
            </text>
          </g>
        );
      })}

      {/* Dolgun Cartoon 2D Kırmızı Çift Katlı Otobüs */}
      {units.length > 0 && (
        <g
          className="bus-marker"
          transform={`translate(${activePoint.x}, ${activePoint.y})`}
          style={{ pointerEvents: 'none' }}
        >
          <ellipse cx="0" cy="-14" rx="27" ry="4.8" fill="rgba(24,34,51,0.22)" />
          {/* Hareket / Egzoz Bulutçukları */}
          <circle cx="-37" cy="-24" r="4" fill="#FFFFFF" stroke="#182233" strokeOpacity="0.45" strokeWidth="1.2" />
          <circle cx="-44" cy="-28" r="2.8" fill="#FFFFFF" stroke="#182233" strokeOpacity="0.35" strokeWidth="1.1" />

          <g transform="translate(-31, -60)" strokeLinecap="round" strokeLinejoin="round">
            {/* Ana Gövde */}
            <rect x="2" y="3" width="58" height="37" rx="7" fill="#E0242B" stroke="#182233" strokeWidth="2" />
            {/* Üst Tavan Parıltısı */}
            <path d="M9,6.5 H51" stroke="#FF6B6B" strokeWidth="2.2" />
            {/* Orta Krem Şerit */}
            <rect x="2" y="20" width="58" height="4" fill="#FFF8E6" stroke="#182233" strokeWidth="1" />
            {/* Üst Kat Pencereleri */}
            <rect x="7" y="9" width="10" height="8.5" rx="2" fill="#DFF2FC" stroke="#182233" strokeWidth="1.3" />
            <rect x="20" y="9" width="10" height="8.5" rx="2" fill="#DFF2FC" stroke="#182233" strokeWidth="1.3" />
            <rect x="33" y="9" width="10" height="8.5" rx="2" fill="#DFF2FC" stroke="#182233" strokeWidth="1.3" />
            <rect x="46" y="9" width="9" height="8.5" rx="2" fill="#FFF2B2" stroke="#182233" strokeWidth="1.3" />
            {/* Alt Kat Kapı & Pencereler */}
            <rect x="7" y="26" width="9.5" height="12.5" rx="1.5" fill="#182233" />
            <rect x="20" y="26.5" width="11.5" height="8.5" rx="2" fill="#DFF2FC" stroke="#182233" strokeWidth="1.3" />
            <rect x="34.5" y="26.5" width="11.5" height="8.5" rx="2" fill="#DFF2FC" stroke="#182233" strokeWidth="1.3" />
            <rect x="49" y="26" width="7" height="10" rx="1.5" fill="#FFF2B2" stroke="#182233" strokeWidth="1.3" />
            {/* Cam Parıltıları */}
            <line x1="9" y1="11" x2="11" y2="15" stroke="#FFFFFF" strokeWidth="1.4" />
            <line x1="22" y1="11" x2="24" y2="15" stroke="#FFFFFF" strokeWidth="1.4" />
            <line x1="35" y1="11" x2="37" y2="15" stroke="#FFFFFF" strokeWidth="1.4" />
            {/* Ön Far */}
            <circle cx="59.5" cy="34" r="2.6" fill="#FFE047" stroke="#182233" strokeWidth="1.3" />
            {/* Dolgun Tekerlekler */}
            <circle cx="16" cy="41.5" r="6" fill="#182233" />
            <circle cx="16" cy="41.5" r="2.6" fill="#EAE3D5" />
            <circle cx="46" cy="41.5" r="6" fill="#182233" />
            <circle cx="46" cy="41.5" r="2.6" fill="#EAE3D5" />
          </g>
        </g>
      )}
    </svg>
  );
}
