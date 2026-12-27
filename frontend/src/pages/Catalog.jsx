import { useEffect } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Camera, Search } from "lucide-react";
import Home from "./Home.jsx";

export default function Catalog() {
  return <><div className="mb-5 flex items-center justify-between"><Link to="/" className="inline-flex items-center gap-2 text-xs text-slate-400 hover:text-teal-300"><ArrowLeft size={14} />Back to scam check</Link><span className="inline-flex items-center gap-2 rounded-full border border-slate-800 px-3 py-1.5 text-[10px] text-slate-400"><Camera size={13} className="text-teal-300" />Catalog image retrieval</span></div><Home /></>;
}
