const stars = [
  [83, 120, 1.4], [184, 208, 1], [305, 93, 1.5], [411, 190, 1], [528, 78, 1.2], [625, 224, 1.3],
  [722, 111, 1], [827, 194, 1.5], [967, 94, 1], [1068, 165, 1.2], [1170, 85, 1.5], [1298, 189, 1],
  [1435, 104, 1.2], [1522, 234, 1], [141, 332, 1], [392, 297, 1.2], [988, 298, 1], [1267, 335, 1.3],
];

export default function TrustlensScene() {
  return (
    <svg className="trustlens-scene" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="night-sky" x1="0" y1="0" x2=".8" y2="1"><stop stopColor="#07101f" /><stop offset=".5" stopColor="#0c1d36" /><stop offset="1" stopColor="#101a2b" /></linearGradient>
        <radialGradient id="lens-glow"><stop stopColor="#a8ddff" stopOpacity=".5" /><stop offset=".28" stopColor="#6da9e3" stopOpacity=".19" /><stop offset="1" stopColor="#3974bd" stopOpacity="0" /></radialGradient>
        <linearGradient id="ridge-back" x1="0" y1="0" x2="0" y2="1"><stop stopColor="#60799b" stopOpacity=".76" /><stop offset="1" stopColor="#172a44" stopOpacity=".2" /></linearGradient>
        <linearGradient id="ridge-front" x1="0" y1="0" x2=".3" y2="1"><stop stopColor="#233e5d" /><stop offset="1" stopColor="#080f1b" /></linearGradient>
        <linearGradient id="horizon" x1="0" y1="0" x2="1" y2="0"><stop stopColor="#0b1930" stopOpacity="0" /><stop offset=".5" stopColor="#6ba9de" stopOpacity=".5" /><stop offset="1" stopColor="#0b1930" stopOpacity="0" /></linearGradient>
        <filter id="soft-glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="22" /></filter>
        <filter id="mist" x="-20%" y="-100%" width="140%" height="300%"><feGaussianBlur stdDeviation="30" /></filter>
      </defs>
      <rect width="1600" height="1000" fill="url(#night-sky)" />
      <ellipse cx="1090" cy="410" rx="570" ry="360" fill="url(#lens-glow)" />
      {stars.map(([cx, cy, r], i) => <circle key={i} cx={cx} cy={cy} r={r} fill="#d7eaff" opacity={i % 3 === 0 ? ".65" : ".35"} />)}
      <path d="M0 444 112 402l84 42 105-117 76 68 109-127 78 83 92-37 94 120 73-70 91 51 92-124 88 97 75-40 118 104 92-62 121 50v195H0Z" fill="url(#ridge-back)" opacity=".78" />
      <path d="m0 526 150-84 92 43 129-105 101 117 90-48 139 90 106-123 96 69 132-112 112 118 112-73 136 75v169H0Z" fill="#12233a" opacity=".9" />
      <circle cx="1122" cy="412" r="240" fill="none" stroke="#c1e4ff" strokeOpacity=".08" strokeWidth="1" />
      <circle cx="1122" cy="412" r="194" fill="none" stroke="#bbdcfb" strokeOpacity=".15" strokeWidth="1.3" />
      <circle cx="1122" cy="412" r="146" fill="none" stroke="#d5edff" strokeOpacity=".65" strokeWidth="2" />
      <circle cx="1122" cy="412" r="143" fill="none" stroke="#8acaff" strokeOpacity=".35" strokeWidth="8" filter="url(#soft-glow)" />
      <path d="M1122 267a145 145 0 0 1 130 81" fill="none" stroke="#e5f5ff" strokeOpacity=".9" strokeWidth="2" />
      <path d="M979 428a144 144 0 0 0 101 126" fill="none" stroke="#7bb9ef" strokeOpacity=".52" strokeWidth="1.5" />
      <path d="M0 585c216-43 351-37 531 6 160 38 247 31 408-5 226-50 429-34 661 11v403H0Z" fill="url(#ridge-front)" />
      <path d="M0 625c236-47 403-4 603 29 176 29 294-36 462-38 198-3 335 46 535 19" fill="none" stroke="url(#horizon)" strokeWidth="2" />
      <ellipse cx="792" cy="614" rx="650" ry="55" fill="#88c6f5" opacity=".07" filter="url(#mist)" />
      <path d="M0 722c268-43 448-6 652 33 171 33 358-55 524-39 157 15 279 62 424 52M0 824c241-37 407 2 633 40 224 38 347-48 543-29 160 16 275 53 424 50M0 924c285-26 435 24 659 42 212 17 378-42 569-25 138 12 246 39 372 37" fill="none" stroke="#7faad0" strokeOpacity=".1" strokeWidth="1" />
      <path d="M0 0h1600v1000H0Z" fill="url(#night-sky)" opacity=".14" />
      <rect y="720" width="1600" height="280" fill="#05080d" opacity=".52" />
    </svg>
  );
}
