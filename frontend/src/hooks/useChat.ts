import { useState, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import type { QueryHistoryItem, Citation } from '../types';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  isStreaming?: boolean;
}

export function useChat() {
  const queryClient = useQueryClient();
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  // Fetch history
  const { data: history } = useQuery({
    queryKey: ['chatHistory'],
    queryFn: async () => {
      const res = await apiClient.get<QueryHistoryItem[]>('/query/history');
      return res.data;
    }
  });

  // Regular non-streaming ask (fallback if needed)
  const askMutation = useMutation({
    mutationFn: async (params: { question: string, doc_ids: number[] }) => {
      const res = await apiClient.post('/query/ask', params);
      return res.data;
    }
  });

  // Streaming approach using SSE
  const askQuestionStream = useCallback((question: string, docIds: number[]) => {
    if (!question.trim() || docIds.length === 0) return;

    const userMessageId = Date.now().toString();
    const assistantMessageId = (Date.now() + 1).toString();

    // Add user question instantly
    setMessages(prev => [...prev, {
      id: userMessageId,
      role: 'user',
      content: question
    }]);

    // Add empty assistant response to stream into
    setMessages(prev => [...prev, {
      id: assistantMessageId,
      role: 'assistant',
      content: '',
      isStreaming: true,
      citations: []
    }]);

    // Setup SSE Request
    // We have to use native fetch for SSE because axios doesn't support it well natively
    const token = localStorage.getItem('token');
    
    fetch('/api/query/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ question, doc_ids: docIds, top_k: 5 })
    }).then(async (response) => {
      if (!response.body) return;
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        
        // Parse SSE lines
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || ''; // keep incomplete chunk in buffer
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.slice(6);
            if (!dataStr) continue;
            
            try {
              const event = JSON.parse(dataStr);
              
              if (event.type === 'citations') {
                setMessages(prev => prev.map(msg => 
                  msg.id === assistantMessageId 
                    ? { ...msg, citations: event.data } 
                    : msg
                ));
              } else if (event.type === 'token') {
                setMessages(prev => prev.map(msg => 
                  msg.id === assistantMessageId 
                    ? { ...msg, content: msg.content + event.data } 
                    : msg
                ));
              } else if (event.type === 'done') {
                setMessages(prev => prev.map(msg => 
                  msg.id === assistantMessageId 
                    ? { ...msg, content: event.data, isStreaming: false } 
                    : msg
                ));
                queryClient.invalidateQueries({ queryKey: ['chatHistory'] });
              }
            } catch (e) {
              console.error("Error parsing SSE data", e);
            }
          }
        }
      }
    }).catch(err => {
      console.error("Stream failed", err);
      setMessages(prev => prev.map(msg => 
        msg.id === assistantMessageId 
          ? { ...msg, content: 'Error connecting to the server.', isStreaming: false } 
          : msg
      ));
    });
  }, [queryClient]);

  const clearMessages = () => setMessages([]);

  return {
    messages,
    history,
    askQuestionStream,
    askMutation,
    clearMessages
  };
}
