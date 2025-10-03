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
    loadChatHistory();
    
    // Add initial welcome message if no history
    if (messages.length === 0) {
      const welcomeMessage = {
        id: 'welcome_' + Date.now(),
        sender: 'bot',
        message: "Hello! I'm your Personal Loan Assistant. I can help you with loan applications, eligibility criteria, EMI calculations, document requirements, and more. How can I assist you today?",
        timestamp: new Date().toISOString(),
        sources: ['Welcome Message']
      };
      setMessages([welcomeMessage]);
    }
  }, []);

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

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      id: 'user_' + Date.now(),
      sender: 'user',
      message: inputMessage.trim(),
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

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const quickQuestions = [
    "What are the eligibility criteria for personal loan?",
    "What documents do I need?",
    "How to check my loan application status?",
    "What are the EMI payment dates?",
    "How to calculate my loan EMI?"
  ];

  const handleQuickQuestion = (question) => {
    setInputMessage(question);
    inputRef.current?.focus();
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50">
      <Toaster position="top-right" richColors />
      
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center text-white font-bold text-lg">
                TN
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">Tata Neu Personal Loan Assistant</h1>
                <p className="text-sm text-gray-500">Get instant help with your loan queries</p>
              </div>
            </div>
            <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
              Online
            </Badge>
          </div>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          
          {/* Quick Questions Sidebar */}
          <div className="lg:col-span-1 space-y-4">
            <Card className="bg-white/60 backdrop-blur-sm border-0 shadow-sm">
              <CardContent className="p-4">
                <h3 className="font-semibold text-gray-900 mb-3">Quick Questions</h3>
                <div className="space-y-2">
                  {quickQuestions.map((question, index) => (
                    <button
                      key={index}
                      onClick={() => handleQuickQuestion(question)}
                      className="w-full text-left p-2 text-sm text-gray-700 hover:bg-blue-50 rounded-lg transition-colors duration-200"
                    >
                      {question}
                    </button>
                  ))}
                </div>
              </CardContent>
            </Card>
            
            <Card className="bg-white/60 backdrop-blur-sm border-0 shadow-sm">
              <CardContent className="p-4">
                <h3 className="font-semibold text-gray-900 mb-3">Need More Help?</h3>
                <p className="text-sm text-gray-600 mb-3">
                  For complex queries or personal assistance, contact our support team.
                </p>
                <Button 
                  variant="outline" 
                  className="w-full text-blue-600 border-blue-200 hover:bg-blue-50"
                  onClick={() => toast.info('Contact support: customercare@tataneu.com')}
                >
                  Contact Support
                </Button>
              </CardContent>
            </Card>
          </div>

          {/* Main Chat Area */}
          <div className="lg:col-span-3">
            <Card className="h-[600px] bg-white/70 backdrop-blur-sm border-0 shadow-lg">
              <CardContent className="p-0 h-full flex flex-col">
                
                {/* Messages Area */}
                <ScrollArea className="flex-1 p-4">
                  <div className="space-y-4">
                    {messages.map((msg) => (
                      <div key={msg.id} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`flex items-start space-x-2 max-w-[80%] ${
                          msg.sender === 'user' ? 'flex-row-reverse space-x-reverse' : ''
                        }`}>
                          <Avatar className="w-8 h-8 flex-shrink-0">
                            {msg.sender === 'user' ? (
                              <>
                                <AvatarImage src="" />
                                <AvatarFallback className="bg-blue-600 text-white text-xs">You</AvatarFallback>
                              </>
                            ) : (
                              <>
                                <AvatarImage src="" />
                                <AvatarFallback className="bg-indigo-600 text-white text-xs">TN</AvatarFallback>
                              </>
                            )}
                          </Avatar>
                          
                          <div className={`rounded-2xl px-4 py-2 ${
                            msg.sender === 'user' 
                              ? 'bg-blue-600 text-white ml-2' 
                              : 'bg-gray-100 text-gray-900 mr-2'
                          }`}>
                            <p className="text-sm whitespace-pre-wrap">{msg.message}</p>
                            <div className="flex items-center justify-between mt-1">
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
                            <AvatarImage src="" />
                            <AvatarFallback className="bg-indigo-600 text-white text-xs">TN</AvatarFallback>
                          </Avatar>
                          <div className="bg-gray-100 rounded-2xl px-4 py-2 mr-2">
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
                
                <Separator />
                
                {/* Input Area */}
                <div className="p-4">
                  <form onSubmit={sendMessage} className="flex space-x-2">
                    <Input
                      ref={inputRef}
                      value={inputMessage}
                      onChange={(e) => setInputMessage(e.target.value)}
                      placeholder="Ask about loans, eligibility, EMI, documents..."
                      disabled={isLoading}
                      className="flex-1 bg-white/80 border-gray-200 focus:border-blue-400 focus:ring-blue-400"
                      data-testid="chat-input"
                    />
                    <Button 
                      type="submit" 
                      disabled={isLoading || !inputMessage.trim()}
                      className="bg-blue-600 hover:bg-blue-700 px-6"
                      data-testid="send-message-btn"
                    >
                      {isLoading ? 'Sending...' : 'Send'}
                    </Button>
                  </form>
                  
                  <div className="mt-2 text-xs text-gray-500 text-center">
                    This chatbot can help with personal loan queries. For account-specific issues, please contact customer support.
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
      
      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-8">
        <div className="max-w-6xl mx-auto px-4 py-6">
          <div className="text-center text-sm text-gray-500">
            <p>© 2024 Tata Neu. All loan offers are subject to verification and approval by respective lenders.</p>
            <p className="mt-1">For support: customercare@tataneu.com | Available 7 AM to 12 AM</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
