import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Card, CardContent } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Separator } from './components/ui/separator';
import { Avatar, AvatarImage, AvatarFallback } from './components/ui/avatar';
import { ScrollArea } from './components/ui/scroll-area';
import { toast } from 'sonner';
import { Toaster } from './components/ui/sonner';
import { Mic, CreditCard, Calculator, FileText, Clock, HelpCircle } from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  const [isTyping, setIsTyping] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  useEffect(() => {
    // Load chat history on component mount
    if (showChat && messages.length === 0) {
      loadChatHistory();
    }
  }, [showChat]);

  const loadChatHistory = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/chat/history/${sessionId}`);
      if (response.data.messages && response.data.messages.length > 0) {
        const formattedMessages = response.data.messages.map(msg => ({
          id: msg.id,
          sender: msg.sender,
          message: msg.message,
          timestamp: msg.timestamp,
          sources: msg.metadata?.sources || []
        }));
        setMessages(formattedMessages);
      }
    } catch (error) {
      console.error('Failed to load chat history:', error);
    }
  };

  const sendMessage = async (messageText) => {
    if (!messageText.trim() || isLoading) return;

    const userMessage = {
      id: 'user_' + Date.now(),
      sender: 'user',
      message: messageText.trim(),
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setIsTyping(true);

    try {
      const response = await axios.post(`${BACKEND_URL}/api/chat`, {
        session_id: sessionId,
        message: userMessage.message
      });

      const botMessage = {
        id: response.data.message_id || 'bot_' + Date.now(),
        sender: 'bot',
        message: response.data.message,
        timestamp: new Date().toISOString(),
        sources: response.data.sources || [],
        confidence: response.data.confidence
      };

      setIsTyping(false);
      setMessages(prev => [...prev, botMessage]);
      
    } catch (error) {
      setIsTyping(false);
      console.error('Failed to send message:', error);
      toast.error('Failed to send message. Please try again.');
      
      const errorMessage = {
        id: 'error_' + Date.now(),
        sender: 'bot',
        message: 'I\'m experiencing technical difficulties. Please try again or contact our customer service team.',
        timestamp: new Date().toISOString(),
        sources: ['Error']
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickAction = (question) => {
    setShowChat(true);
    setTimeout(() => {
      sendMessage(question);
    }, 100);
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const formatMessage = (message) => {
    // Replace CTA link tags with clickable buttons
    const ctaLinkRegex = /<cta_link>(.*?)<\/cta_link>/g;
    
    if (ctaLinkRegex.test(message)) {
      const parts = message.split(ctaLinkRegex);
      return (
        <div>
          {parts.map((part, index) => {
            if (part.startsWith('https://www.tataneu.com')) {
              return (
                <div key={index} className="mt-3 pt-3 border-t border-gray-200">
                  <a
                    href={part}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors duration-200"
                  >
                    <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5-5 5M6 12h12" />
                    </svg>
                    Apply for Personal Loan
                  </a>
                </div>
              );
            }
            return <span key={index}>{part}</span>;
          })}
        </div>
      );
    }
    
    return <span className="whitespace-pre-wrap">{message}</span>;
  };

  if (!showChat) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
        <Toaster position="top-center" richColors />
        
        {/* Main Landing Interface */}
        <div className="flex flex-col items-center justify-center min-h-screen px-6 py-8">
          
          {/* Header */}
          <div className="text-center mb-8">
            <h1 className="text-2xl font-bold text-gray-900 mb-2">NeuGenie</h1>
          </div>

          {/* 3D Sphere */}
          <div className="mb-8">
            <div className="w-32 h-32 rounded-full bg-gradient-to-br from-purple-100 via-blue-50 to-gray-100 shadow-2xl relative overflow-hidden">
              <div className="absolute inset-2 rounded-full bg-gradient-to-br from-white/60 via-purple-50/40 to-transparent"></div>
              <div className="absolute inset-4 rounded-full bg-gradient-to-br from-white/80 via-transparent to-purple-100/30"></div>
              <div className="absolute top-6 left-8 w-12 h-12 rounded-full bg-gradient-to-br from-white/90 to-transparent blur-sm"></div>
            </div>
          </div>

          {/* Personalized Greeting */}
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-gray-900 mb-2">
              Hey there,
            </h2>
            <p className="text-3xl font-bold text-gray-900 mb-4">
              How can I help you today?
            </p>
          </div>

          {/* Quick Action Cards */}
          <div className="grid grid-cols-2 gap-4 w-full max-w-md mb-12">
            <Card 
              className="bg-white border border-gray-100 shadow-sm hover:shadow-md transition-all duration-200 cursor-pointer"
              onClick={() => handleQuickAction('What are the eligibility criteria for personal loan?')}
            >
              <CardContent className="p-6 text-center">
                <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-3">
                  <CreditCard className="w-6 h-6 text-blue-600" />
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">Eligibility</h3>
                <p className="text-sm text-gray-600">
                  Check if you qualify for a personal loan
                </p>
              </CardContent>
            </Card>

            <Card 
              className="bg-white border border-gray-100 shadow-sm hover:shadow-md transition-all duration-200 cursor-pointer"
              onClick={() => handleQuickAction('How to calculate my loan EMI?')}
            >
              <CardContent className="p-6 text-center">
                <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-3">
                  <Calculator className="w-6 h-6 text-green-600" />
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">EMI Calculator</h3>
                <p className="text-sm text-gray-600">
                  Calculate your monthly payments
                </p>
              </CardContent>
            </Card>

            <Card 
              className="bg-white border border-gray-100 shadow-sm hover:shadow-md transition-all duration-200 cursor-pointer"
              onClick={() => handleQuickAction('What documents do I need for personal loan?')}
            >
              <CardContent className="p-6 text-center">
                <div className="w-12 h-12 bg-purple-100 rounded-full flex items-center justify-center mx-auto mb-3">
                  <FileText className="w-6 h-6 text-purple-600" />
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">Documents</h3>
                <p className="text-sm text-gray-600">
                  Required documents list
                </p>
              </CardContent>
            </Card>

            <Card 
              className="bg-white border border-gray-100 shadow-sm hover:shadow-md transition-all duration-200 cursor-pointer"
              onClick={() => handleQuickAction('How to check my loan application status?')}
            >
              <CardContent className="p-6 text-center">
                <div className="w-12 h-12 bg-orange-100 rounded-full flex items-center justify-center mx-auto mb-3">
                  <Clock className="w-6 h-6 text-orange-600" />
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">Loan Status</h3>
                <p className="text-sm text-gray-600">
                  Check application progress
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Trust Badge */}
          <div className="flex items-center justify-center mb-8">
            <div className="flex items-center space-x-2 text-sm text-gray-500">
              <div className="w-2 h-2 bg-red-400 rounded-full"></div>
              <span>TRUSTED BY 10K+ USERS</span>
            </div>
          </div>

          {/* Search Input */}
          <div className="w-full max-w-md">
            <div className="relative">
              <Input
                ref={inputRef}
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    setShowChat(true);
                    setTimeout(() => sendMessage(inputMessage), 100);
                  }
                }}
                placeholder="Ask anything"
                className="w-full h-14 pl-6 pr-16 rounded-full border border-gray-200 text-gray-700 text-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                data-testid="main-search-input"
              />
              <div className="absolute right-3 top-1/2 transform -translate-y-1/2 flex space-x-2">
                <button className="p-2 rounded-full hover:bg-gray-100 transition-colors">
                  <Mic className="w-5 h-5 text-gray-400" />
                </button>
                <button 
                  onClick={() => {
                    if (inputMessage.trim()) {
                      setShowChat(true);
                      setTimeout(() => sendMessage(inputMessage), 100);
                    }
                  }}
                  className="p-2 rounded-full hover:bg-gray-100 transition-colors"
                >
                  <HelpCircle className="w-5 h-5 text-gray-400" />
                </button>
              </div>
            </div>
          </div>

          {/* Footer */}
          <div className="mt-12 text-center text-xs text-gray-400 max-w-sm">
            © 2024 Tata Neu. All loan offers are subject to verification and approval by respective lenders.
          </div>
        </div>
      </div>
    );
  }

  // Chat Interface
  return (
    <div className="min-h-screen bg-white">
      <Toaster position="top-right" richColors />
      
      {/* Chat Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-10">
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center space-x-3">
            <button 
              onClick={() => setShowChat(false)}
              className="p-2 rounded-full hover:bg-gray-100"
            >
              <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
              <span className="text-white font-bold text-sm">TN</span>
            </div>
            <div>
              <h1 className="font-semibold text-gray-900">Personal Loan Assistant</h1>
              <p className="text-xs text-gray-500">Online</p>
            </div>
          </div>
        </div>
      </header>

      {/* Messages Area */}
      <ScrollArea className="flex-1 px-4 py-6" style={{height: 'calc(100vh - 140px)'}}>
        <div className="space-y-4 max-w-2xl mx-auto">
          {messages.map((msg) => (
            <div key={msg.id} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`flex items-start space-x-2 max-w-[80%] ${
                msg.sender === 'user' ? 'flex-row-reverse space-x-reverse' : ''
              }`}>
                <Avatar className="w-8 h-8 flex-shrink-0">
                  {msg.sender === 'user' ? (
                    <AvatarFallback className="bg-blue-500 text-white text-xs">You</AvatarFallback>
                  ) : (
                    <AvatarFallback className="bg-purple-500 text-white text-xs">TN</AvatarFallback>
                  )}
                </Avatar>
                
                <div className={`rounded-2xl px-4 py-3 ${
                  msg.sender === 'user' 
                    ? 'bg-blue-500 text-white ml-2' 
                    : 'bg-gray-100 text-gray-900 mr-2'
                }`}>
                  <div className="text-sm">
                    {formatMessage(msg.message)}
                  </div>
                  <div className="flex items-center justify-between mt-2">
                    <span className={`text-xs ${
                      msg.sender === 'user' ? 'text-blue-100' : 'text-gray-500'
                    }`}>
                      {formatTimestamp(msg.timestamp)}
                    </span>
                    {msg.confidence && (
                      <Badge variant="secondary" className="ml-2 text-xs">
                        {Math.round(msg.confidence * 100)}% match
                      </Badge>
                    )}
                  </div>
                  
                  {msg.sources && msg.sources.length > 0 && msg.sender === 'bot' && (
                    <div className="mt-2 pt-2 border-t border-gray-200">
                      <p className="text-xs text-gray-500 mb-1">Sources:</p>
                      <div className="flex flex-wrap gap-1">
                        {msg.sources.map((source, index) => (
                          <Badge key={index} variant="outline" className="text-xs">
                            {source}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
          
          {/* Typing Indicator */}
          {isTyping && (
            <div className="flex justify-start">
              <div className="flex items-start space-x-2 max-w-[80%]">
                <Avatar className="w-8 h-8 flex-shrink-0">
                  <AvatarFallback className="bg-purple-500 text-white text-xs">TN</AvatarFallback>
                </Avatar>
                <div className="bg-gray-100 rounded-2xl px-4 py-3 mr-2">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0ms'}}></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '150ms'}}></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '300ms'}}></div>
                  </div>
                </div>
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>
      </ScrollArea>
      
      {/* Input Area */}
      <div className="border-t border-gray-100 p-4">
        <div className="max-w-2xl mx-auto">
          <div className="flex space-x-2">
            <Input
              ref={inputRef}
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={(e) => {
                if (e.key === 'Enter') {
                  sendMessage(inputMessage);
                }
              }}
              placeholder="Type your message..."
              disabled={isLoading}
              className="flex-1 rounded-full border-gray-200"
              data-testid="chat-input"
            />
            <Button 
              onClick={() => sendMessage(inputMessage)}
              disabled={isLoading || !inputMessage.trim()}
              className="rounded-full bg-blue-500 hover:bg-blue-600 px-6"
              data-testid="send-message-btn"
            >
              {isLoading ? 'Sending...' : 'Send'}
            </Button>
          </div>
          
          <div className="mt-2 text-xs text-gray-500 text-center">
            This chatbot can help with personal loan queries. For account-specific issues, please contact customer support.
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
