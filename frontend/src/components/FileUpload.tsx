import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { UploadCloud, File, Loader2 } from 'lucide-react';
import { useDocuments } from '../hooks/useDocuments';

export function FileUpload() {
  const { uploadDocument } = useDocuments();
  const [uploadingFiles, setUploadingFiles] = useState<{name: string, progress: number}[]>([]);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    for (const file of acceptedFiles) {
      setUploadingFiles(prev => [...prev, { name: file.name, progress: 0 }]);
      
      try {
        await uploadDocument(file);
        setUploadingFiles(prev => prev.filter(f => f.name !== file.name));
      } catch (err) {
        console.error(`Failed to upload ${file.name}`, err);
        setUploadingFiles(prev => prev.map(f => f.name === file.name ? { ...f, error: true } : f));
      }
    }
  }, [uploadDocument]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ 
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
      'image/png': ['.png'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'text/plain': ['.txt']
    },
    maxSize: 50 * 1024 * 1024 // 50MB
  });

  return (
    <div className="mb-6">
      <div 
        {...getRootProps()} 
        className={`glass-panel border-2 border-dashed p-8 text-center cursor-pointer transition-all duration-300 ease-in-out ${
          isDragActive ? 'border-primary bg-primary/10 scale-[1.02]' : 'border-white/20 hover:border-white/40 hover:bg-white/5'
        }`}
      >
        <input {...getInputProps()} />
        <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mx-auto mb-4">
          <UploadCloud className={`w-8 h-8 ${isDragActive ? 'text-primary' : 'text-white/60'}`} />
        </div>
        <p className="text-lg font-medium text-white mb-2">
          {isDragActive ? "Drop files here" : "Drag & drop files"}
        </p>
        <p className="text-white/50 text-sm">
          Supports PDF, Word, Excel, PPTX, Images (up to 50MB)
        </p>
      </div>

      {uploadingFiles.length > 0 && (
        <div className="mt-4 space-y-3">
          {uploadingFiles.map((file, idx) => (
            <div key={idx} className="glass-panel p-3 flex items-center justify-between text-sm">
              <div className="flex items-center space-x-3 overflow-hidden">
                <File className="w-5 h-5 text-primary flex-shrink-0" />
                <span className="truncate text-white/90">{file.name}</span>
              </div>
              <Loader2 className="w-4 h-4 text-primary animate-spin flex-shrink-0" />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
