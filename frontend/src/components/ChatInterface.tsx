import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Send, Bot, User, Trash2 } from 'lucide-react';
import { useChat } from '../hooks/useChat';
import { useAppStore } from '../store/useAppStore';
import { CitationPanel } from './CitationPanel';

export function ChatInterface() {
  const [input, setInput] = useState('');
  const { messages, askQuestionStream, clearMessages } = useChat();
  const { selectedDocs } = useAppStore();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || selectedDocs.length === 0) return;
    
    askQuestionStream(input, selectedDocs);
    setInput('');
  };

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)]">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 pb-4 border-b border-white/10">
        <div>
          <h2 className="text-xl font-bold text-white">Chat with Documents</h2>
          <p className="text-white/50 text-sm">
            {selectedDocs.length > 0 
              ? `${selectedDocs.length} document(s) selected for context`
              : 'Select documents from the sidebar to begin'}
          </p>
        </div>
        <button 
          onClick={clearMessages}
          className="text-white/50 hover:text-white p-2 rounded-lg hover:bg-white/5 transition-colors"
          title="Clear Chat"
        >
          <Trash2 className="w-5 h-5" />
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto pr-4 space-y-6 pb-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-white/30 space-y-4">
            <Bot className="w-16 h-16 opacity-50" />
            <p>Ask anything about your selected documents.</p>
          </div>
        ) : (
          messages.map((msg) => (
            <div 
              key={msg.id} 
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div className={`flex max-w-[85%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                
                <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center mt-1
                  ${msg.role === 'user' ? 'bg-primary text-white ml-3' : 'bg-white/10 text-primary mr-3'}`}
                >
                  {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>

                <div className={`glass-panel p-4 ${msg.role === 'user' ? 'bg-primary/10 border-primary/20' : ''}`}>
                  <div className="prose prose-invert max-w-none text-sm">
                    {msg.isStreaming && msg.content === '' ? (
                      <span className="flex space-x-1">
                        <span className="w-2 h-2 bg-primary rounded-full animate-bounce"></span>
                        <span className="w-2 h-2 bg-primary rounded-full animate-bounce delay-75"></span>
                        <span className="w-2 h-2 bg-primary rounded-full animate-bounce delay-150"></span>
                      </span>
                    ) : (
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {msg.content}
                      </ReactMarkdown>
                    )}
                  </div>
                  
                  <CitationPanel citations={msg.citations} />
                </div>
              </div>
            </div>
          ))
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="pt-4">
        <form onSubmit={handleSubmit} className="relative">
          <input
            type="text"
            className="glass-input w-full pr-14 py-4 rounded-2xl bg-white/5 border-white/10"
            placeholder={selectedDocs.length === 0 ? 'Select documents first...' : 'Ask a question...'}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={selectedDocs.length === 0}
          />
          <button
            type="submit"
            disabled={!input.trim() || selectedDocs.length === 0}
            className="absolute right-2 top-2 bottom-2 bg-primary hover:bg-primary/90 text-white p-3 rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>
      </div>
    </div>
  );
}
