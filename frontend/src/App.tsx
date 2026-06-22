import { Auth } from './components/Auth';
import { FileUpload } from './components/FileUpload';
import { DocumentList } from './components/DocumentList';
import { ChatInterface } from './components/ChatInterface';
import { useAppStore } from './store/useAppStore';
import { LogOut, BrainCircuit } from 'lucide-react';

export default function App() {
  const { user, token, logout } = useAppStore();

  if (!token || !user) {
    return <Auth />;
  }

  return (
    <div className="min-h-screen bg-background text-foreground flex overflow-hidden">
      
      {/* Sidebar */}
      <aside className="w-80 border-r border-white/10 flex flex-col bg-black/20 backdrop-blur-xl">
        <div className="p-6 border-b border-white/10 flex items-center space-x-3">
          <div className="w-10 h-10 bg-primary/20 rounded-xl flex items-center justify-center">
            <BrainCircuit className="w-6 h-6 text-primary" />
          </div>
          <div>
            <h1 className="font-bold text-lg text-white">Multimodal RAG</h1>
            <p className="text-xs text-white/50">Enterprise Intelligence</p>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          <FileUpload />
          <div className="h-px bg-white/10 my-6" />
          <DocumentList />
        </div>

        <div className="p-4 border-t border-white/10 flex justify-between items-center bg-black/40">
          <div className="truncate pr-4">
            <p className="text-sm font-medium text-white truncate">{user.name}</p>
            <p className="text-xs text-white/50 truncate">{user.email}</p>
          </div>
          <button 
            onClick={logout}
            className="p-2 text-white/50 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
            title="Logout"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-8 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] bg-fixed">
        <div className="max-w-5xl mx-auto h-full">
          <div className="glass-panel p-6 h-full border border-white/10 shadow-2xl bg-black/40 backdrop-blur-2xl">
            <ChatInterface />
          </div>
        </div>
      </main>

    </div>
  );
}
