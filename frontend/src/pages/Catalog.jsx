import { Link } from "react-router-dom";
import { ArrowLeft, Camera } from "lucide-react";
import Home from "./Home.jsx";

export default function Catalog() {
  return (
    <>
      <div className="mb-5 flex items-center justify-between">
        <Link to="/" className="btn btn-ghost btn-sm -ml-2"><ArrowLeft size={14} strokeWidth={1.8} /> Back to scam check</Link>
        <span className="chip"><Camera size={13} strokeWidth={1.8} /> Catalog image retrieval</span>
      </div>
      <Home />
    </>
  );
}
