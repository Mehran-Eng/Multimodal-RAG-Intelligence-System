import { useState } from 'react';
import type { Citation } from '../types';
import { ChevronDown, ChevronUp, FileText, Search } from 'lucide-react';

export function CitationPanel({ citations }: { citations?: Citation[] }) {
  const [isOpen, setIsOpen] = useState(false);

  if (!citations || citations.length === 0) return null;

  return (
    <div className="mt-4">
      <button 
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center text-xs font-medium text-primary hover:text-primary/80 transition-colors bg-primary/10 px-3 py-1.5 rounded-full"
      >
        <Search className="w-3 h-3 mr-1.5" />
        {citations.length} Sources Used
        {isOpen ? <ChevronUp className="w-3 h-3 ml-1.5" /> : <ChevronDown className="w-3 h-3 ml-1.5" />}
      </button>

      {isOpen && (
        <div className="mt-3 space-y-2 animate-slide-up">
          {citations.map((cit, idx) => (
            <div key={idx} className="bg-black/20 border border-white/5 rounded-xl p-3 text-sm">
              <div className="flex items-center text-white/80 font-medium mb-1 border-b border-white/10 pb-2">
                <FileText className="w-4 h-4 mr-2 text-primary" />
                <span className="truncate flex-1">{cit.filename}</span>
                <span className="text-white/40 ml-2 text-xs">Page {cit.page_number}</span>
              </div>
              <p className="text-white/60 text-xs italic line-clamp-3 leading-relaxed mt-2 pl-2 border-l-2 border-primary/30">
                "{cit.text_preview}..."
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
