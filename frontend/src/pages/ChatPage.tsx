/**
 * Chat Page
 * Main chat interface with demo/action modes and podcast features
 */

import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Container,
  Paper,
  TextField,
  Button,
  Stack,
  Chip,
  Avatar,
  Menu,
  MenuItem,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Card,
  CardContent,
  Divider,
  CircularProgress,
  Alert,
  Link,
} from '@mui/material';
import {
  Send,
  AccountCircle,
  Logout,
  AdminPanelSettings,
  WifiOff,
  Wifi,
  Podcasts,
  LightbulbOutlined,
  Star,
} from '@mui/icons-material';
import { styled } from '@mui/material/styles';
import ReactMarkdown from 'react-markdown';
import { apiClient, ChatSource } from '@/api/client';
import { useStore } from '@/store/useStore';

const ChatContainer = styled(Box)(({ theme }) => ({
  display: 'flex',
  flexDirection: 'column',
  height: '100vh',
  background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
}));

const MessagesContainer = styled(Paper)(({ theme }) => ({
  flex: 1,
  overflowY: 'auto',
  padding: theme.spacing(3),
  margin: theme.spacing(2, 0),
  backgroundColor: '#ffffff',
  borderRadius: theme.spacing(2),
  boxShadow: '0 4px 20px rgba(0,0,0,0.1)',
}));

const MessageBubble = styled(Box)<{ isUser?: boolean }>(({ theme, isUser }) => ({
  maxWidth: '75%',
  padding: theme.spacing(1.5, 2),
  borderRadius: theme.spacing(2),
  marginBottom: theme.spacing(2),
  backgroundColor: isUser ? theme.palette.primary.main : theme.palette.grey[100],
  color: isUser ? '#ffffff' : theme.palette.text.primary,
  alignSelf: isUser ? 'flex-end' : 'flex-start',
  boxShadow: isUser ? '0 2px 8px rgba(25,118,210,0.3)' : '0 2px 8px rgba(0,0,0,0.1)',
}));

const InputContainer = styled(Paper)(({ theme }) => ({
  padding: theme.spacing(2),
  borderRadius: theme.spacing(2),
  boxShadow: '0 4px 20px rgba(0,0,0,0.15)',
}));

export default function ChatPage() {
  const navigate = useNavigate();
  const { user, setUser, messages, addMessage, sessionId, setSessionId, mode, setMode, isLoading, setLoading } =
    useStore();
  const [input, setInput] = useState('');
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [showPodcastOptions, setShowPodcastOptions] = useState(false);
  const messagesEndRef = useRef<null | HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = {
      id: Date.now().toString(),
      role: 'user' as const,
      content: input,
      timestamp: new Date(),
    };

    addMessage(userMessage);
    setInput('');
    setLoading(true);

    try {
      const response = await apiClient.sendMessage({
        message: input,
        session_id: sessionId || undefined,
        mode,
      });

      if (!sessionId) {
        setSessionId(response.session_id);
      }

      const assistantMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant' as const,
        content: response.answer,
        sources: response.sources,
        timestamp: new Date(),
        was_gated: response.was_gated,
      };

      addMessage(assistantMessage);
    } catch (error: any) {
      const errorMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant' as const,
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date(),
      };
      addMessage(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleLogout = () => {
    apiClient.logout();
    setUser(null);
    navigate('/login');
  };

  const handleModeChange = (_: React.MouseEvent<HTMLElement>, newMode: 'demo' | 'action' | null) => {
    if (newMode) {
      setMode(newMode);
    }
  };

  const suggestedQuestions = [
    'What products does the company offer?',
    'How can I get technical support?',
    'Tell me about the company mission',
    'What are the pricing options?',
  ];

  return (
    <ChatContainer>
      {/* Header */}
      <AppBar position="static" elevation={0} sx={{ background: 'rgba(255,255,255,0.1)', backdropFilter: 'blur(10px)' }}>
        <Toolbar>
          <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700, color: 'white' }}>
            Enterprise RAG Chatbot
          </Typography>

          {/* Mode Toggle */}
          <ToggleButtonGroup
            value={mode}
            exclusive
            onChange={handleModeChange}
            size="small"
            sx={{ mr: 2, bgcolor: 'rgba(255,255,255,0.9)' }}
          >
            <ToggleButton value="demo">
              <Tooltip title="Demo mode - Offline, uses cached data">
                <Stack direction="row" spacing={1} alignItems="center">
                  <WifiOff fontSize="small" />
                  <span>Demo</span>
                </Stack>
              </Tooltip>
            </ToggleButton>
            <ToggleButton value="action">
              <Tooltip title="Action mode - Live AI with full data access">
                <Stack direction="row" spacing={1} alignItems="center">
                  <Wifi fontSize="small" />
                  <span>Action</span>
                </Stack>
              </Tooltip>
            </ToggleButton>
          </ToggleButtonGroup>

          {/* User Menu */}
          <Chip
            avatar={<Avatar>{user?.username[0].toUpperCase()}</Avatar>}
            label={user?.username}
            onClick={(e) => setAnchorEl(e.currentTarget)}
            sx={{ bgcolor: 'rgba(255,255,255,0.9)', cursor: 'pointer' }}
          />
          <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={() => setAnchorEl(null)}>
            <MenuItem disabled>
              <AccountCircle sx={{ mr: 1 }} />
              {user?.email}
            </MenuItem>
            {user?.is_admin && (
              <MenuItem onClick={() => navigate('/admin')}>
                <AdminPanelSettings sx={{ mr: 1 }} />
                Admin Dashboard
              </MenuItem>
            )}
            <Divider />
            <MenuItem onClick={handleLogout}>
              <Logout sx={{ mr: 1 }} />
              Logout
            </MenuItem>
          </Menu>
        </Toolbar>
      </AppBar>

      {/* Main Content */}
      <Container maxWidth="lg" sx={{ flex: 1, display: 'flex', flexDirection: 'column', py: 2 }}>
        {/* Mode Indicator */}
        <Alert
          severity={mode === 'demo' ? 'info' : 'success'}
          icon={mode === 'demo' ? <WifiOff /> : <Wifi />}
          sx={{ mb: 2 }}
        >
          {mode === 'demo'
            ? 'Demo Mode: Using pre-loaded data (offline)'
            : 'Action Mode: Live AI with full internet access'}
        </Alert>

        {/* Messages */}
        <MessagesContainer>
          {messages.length === 0 ? (
            <Box sx={{ textAlign: 'center', py: 8 }}>
              <Typography variant="h5" gutterBottom fontWeight={600} color="text.secondary">
                How can I help you today?
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 4 }}>
                Ask me anything about our products, services, or company information
              </Typography>

              {/* Suggested Questions */}
              <Typography variant="subtitle2" gutterBottom fontWeight={600} sx={{ mb: 2 }}>
                <LightbulbOutlined sx={{ fontSize: 18, mr: 0.5, verticalAlign: 'middle' }} />
                Suggested Questions:
              </Typography>
              <Stack spacing={1} alignItems="center">
                {suggestedQuestions.map((question, idx) => (
                  <Button
                    key={idx}
                    variant="outlined"
                    onClick={() => setInput(question)}
                    sx={{ maxWidth: 500, width: '100%', textTransform: 'none', justifyContent: 'flex-start' }}
                  >
                    {question}
                  </Button>
                ))}
              </Stack>
            </Box>
          ) : (
            <Stack>
              {messages.map((message) => (
                <Box key={message.id} sx={{ display: 'flex', flexDirection: 'column', alignItems: message.role === 'user' ? 'flex-end' : 'flex-start' }}>
                  <MessageBubble isUser={message.role === 'user'}>
                    {message.role === 'user' ? (
                      <Typography variant="body1">{message.content}</Typography>
                    ) : (
                      <>
                        <ReactMarkdown>{message.content}</ReactMarkdown>
                        {message.sources && message.sources.length > 0 && (
                          <Box sx={{ mt: 2, pt: 1, borderTop: '1px solid rgba(0,0,0,0.1)' }}>
                            <Typography variant="caption" fontWeight={600}>
                              Sources:
                            </Typography>
                            {message.sources.map((source: ChatSource, idx: number) => (
                              <Box key={idx}>
                                <Link href={source.uri} target="_blank" rel="noopener" variant="caption">
                                  {source.title || source.uri}
                                </Link>
                              </Box>
                            ))}
                          </Box>
                        )}
                      </>
                    )}
                  </MessageBubble>
                  {message.role === 'assistant' && (
                    <Box sx={{ display: 'flex', gap: 1, mt: 0.5, ml: 1 }}>
                      <Tooltip title="Generate Podcast">
                        <IconButton size="small" onClick={() => setShowPodcastOptions(true)}>
                          <Podcasts fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Rate this response">
                        <IconButton size="small">
                          <Star fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </Box>
                  )}
                </Box>
              ))}
              {isLoading && (
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
                  <CircularProgress size={20} />
                  <Typography variant="body2" color="text.secondary">
                    Thinking...
                  </Typography>
                </Box>
              )}
              <div ref={messagesEndRef} />
            </Stack>
          )}
        </MessagesContainer>

        {/* Input */}
        <InputContainer>
          <Stack direction="row" spacing={1}>
            <TextField
              fullWidth
              multiline
              maxRows={4}
              placeholder="Type your message..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading}
              variant="outlined"
            />
            <Button
              variant="contained"
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              sx={{ minWidth: 100, height: 56 }}
            >
              <Send />
            </Button>
          </Stack>
        </InputContainer>
      </Container>
    </ChatContainer>
  );
}
