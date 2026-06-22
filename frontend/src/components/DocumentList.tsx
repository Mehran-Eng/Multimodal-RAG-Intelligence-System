import { useDocuments } from '../hooks/useDocuments';
import { useAppStore } from '../store/useAppStore';
import { FileText, Image as ImageIcon, Trash2, CheckCircle2, AlertCircle, Loader2, FileSpreadsheet } from 'lucide-react';

export function DocumentList() {
  const { documents, isLoading, deleteDocument } = useDocuments();
  const { selectedDocs, toggleDocSelection, selectAllDocs, clearSelectedDocs } = useAppStore();

  if (isLoading) return <div className="text-white/50 text-sm p-4">Loading documents...</div>;

  if (!documents || documents.length === 0) {
    return (
      <div className="text-center p-6 bg-white/5 rounded-xl border border-white/10">
        <FileText className="w-10 h-10 text-white/20 mx-auto mb-3" />
        <p className="text-white/60 text-sm">No documents uploaded yet.</p>
      </div>
    );
  }

  const handleSelectAll = () => {
    const readyDocs = documents.filter(d => d.status === 'ready').map(d => d.doc_id);
    if (selectedDocs.length === readyDocs.length) {
      clearSelectedDocs();
    } else {
      selectAllDocs(readyDocs);
    }
  };

  const getIcon = (type: string) => {
    if (['png', 'jpg', 'jpeg'].includes(type)) return <ImageIcon className="w-5 h-5" />;
    if (['xlsx', 'csv'].includes(type)) return <FileSpreadsheet className="w-5 h-5" />;
    return <FileText className="w-5 h-5" />;
  };

  return (
    <div className="space-y-3">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-sm font-medium text-white/80">Your Documents</h3>
        <button 
          onClick={handleSelectAll}
          className="text-xs text-primary hover:text-primary/80"
        >
          {selectedDocs.length === documents.filter(d => d.status === 'ready').length ? 'Deselect All' : 'Select All Ready'}
        </button>
      </div>

      <div className="max-h-[40vh] overflow-y-auto space-y-2 pr-2">
        {documents.map((doc) => {
          const isReady = doc.status === 'ready';
          const isSelected = selectedDocs.includes(doc.doc_id);

          return (
            <div 
              key={doc.doc_id}
              className={`glass-panel p-3 flex items-center justify-between transition-all cursor-pointer ${
                isSelected ? 'border-primary bg-primary/10' : 'hover:bg-white/5 border-transparent'
              } ${!isReady && 'opacity-60 cursor-not-allowed'}`}
              onClick={() => isReady && toggleDocSelection(doc.doc_id)}
            >
              <div className="flex items-center space-x-3 overflow-hidden flex-1">
                <div className={`p-2 rounded-lg ${isSelected ? 'bg-primary/20 text-primary' : 'bg-white/10 text-white/60'}`}>
                  {getIcon(doc.file_type)}
                </div>
                <div className="truncate flex-1">
                  <p className="text-sm font-medium text-white truncate" title={doc.original_filename}>
                    {doc.original_filename}
                  </p>
                  <div className="flex items-center text-xs mt-1">
                    {doc.status === 'processing' && (
                      <span className="text-blue-400 flex items-center">
                        <Loader2 className="w-3 h-3 animate-spin mr-1" />
                        {doc.progress_percent}% Processing
                      </span>
                    )}
                    {doc.status === 'ready' && (
                      <span className="text-green-400 flex items-center">
                        <CheckCircle2 className="w-3 h-3 mr-1" /> Ready
                      </span>
                    )}
                    {doc.status === 'error' && (
                      <span className="text-red-400 flex items-center">
                        <AlertCircle className="w-3 h-3 mr-1" /> Failed
                      </span>
                    )}
                    {doc.status === 'uploading' && (
                      <span className="text-yellow-400">Uploading...</span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center pl-3">
                <button 
                  onClick={(e) => { e.stopPropagation(); deleteDocument(doc.doc_id); }}
                  className="p-1.5 text-white/40 hover:text-red-400 rounded-md hover:bg-red-400/10 transition-colors"
                  title="Delete Document"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
