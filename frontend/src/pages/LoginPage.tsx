/**
 * Login Page
 * Beautiful, professional login interface
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  TextField,
  Button,
  Typography,
  Container,
  Alert,
  Link,
  Divider,
  Stack,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import { ChatBubble, AdminPanelSettings } from '@mui/icons-material';
import { apiClient } from '@/api/client';
import { useStore } from '@/store/useStore';

const GradientBackground = styled(Box)(({ theme }) => ({
  minHeight: '100vh',
  background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
}));

const StyledCard = styled(Card)(({ theme }) => ({
  maxWidth: 450,
  width: '100%',
  borderRadius: theme.spacing(2),
  boxShadow: '0 8px 40px rgba(0,0,0,0.2)',
}));

const LogoBox = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  marginBottom: theme.spacing(3),
  gap: theme.spacing(1),
}));

export default function LoginPage() {
  const navigate = useNavigate();
  const { setUser } = useStore();
  const [isLogin, setIsLogin] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [formData, setFormData] = useState({
    username: '',
    password: '',
    email: '',
    full_name: '',
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      if (isLogin) {
        // Login
        const response = await apiClient.login({
          username: formData.username,
          password: formData.password,
        });
        setUser(response.user);
        navigate('/chat');
      } else {
        // Register
        await apiClient.register({
          username: formData.username,
          password: formData.password,
          email: formData.email,
          full_name: formData.full_name,
        });
        // Auto-login after registration
        const loginResponse = await apiClient.login({
          username: formData.username,
          password: formData.password,
        });
        setUser(loginResponse.user);
        navigate('/chat');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'An error occurred. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <GradientBackground>
      <Container maxWidth="sm">
        <StyledCard>
          <CardContent sx={{ p: 4 }}>
            <LogoBox>
              <ChatBubble sx={{ fontSize: 40, color: 'primary.main' }} />
              <Typography variant="h4" fontWeight={700} color="primary">
                Enterprise RAG
              </Typography>
            </LogoBox>

            <Typography variant="h5" align="center" gutterBottom fontWeight={600}>
              {isLogin ? 'Welcome Back' : 'Create Account'}
            </Typography>

            <Typography variant="body2" align="center" color="text.secondary" sx={{ mb: 3 }}>
              {isLogin
                ? 'Sign in to access your intelligent chatbot'
                : 'Join us to experience AI-powered knowledge assistance'}
            </Typography>

            {error && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {error}
              </Alert>
            )}

            <form onSubmit={handleSubmit}>
              <Stack spacing={2}>
                {!isLogin && (
                  <>
                    <TextField
                      fullWidth
                      label="Email"
                      name="email"
                      type="email"
                      value={formData.email}
                      onChange={handleChange}
                      required={!isLogin}
                      variant="outlined"
                    />
                    <TextField
                      fullWidth
                      label="Full Name"
                      name="full_name"
                      value={formData.full_name}
                      onChange={handleChange}
                      variant="outlined"
                    />
                  </>
                )}

                <TextField
                  fullWidth
                  label="Username"
                  name="username"
                  value={formData.username}
                  onChange={handleChange}
                  required
                  variant="outlined"
                  autoComplete="username"
                />

                <TextField
                  fullWidth
                  label="Password"
                  name="password"
                  type="password"
                  value={formData.password}
                  onChange={handleChange}
                  required
                  variant="outlined"
                  autoComplete={isLogin ? 'current-password' : 'new-password'}
                />

                <Button
                  type="submit"
                  fullWidth
                  variant="contained"
                  size="large"
                  disabled={loading}
                  sx={{ mt: 2, py: 1.5 }}
                >
                  {loading ? 'Please wait...' : isLogin ? 'Sign In' : 'Sign Up'}
                </Button>
              </Stack>
            </form>

            <Divider sx={{ my: 3 }} />

            <Typography variant="body2" align="center">
              {isLogin ? "Don't have an account? " : 'Already have an account? '}
              <Link
                component="button"
                variant="body2"
                onClick={() => {
                  setIsLogin(!isLogin);
                  setError('');
                }}
                sx={{ fontWeight: 600 }}
              >
                {isLogin ? 'Sign Up' : 'Sign In'}
              </Link>
            </Typography>

            <Box sx={{ mt: 3, p: 2, bgcolor: 'grey.50', borderRadius: 1 }}>
              <Typography variant="caption" display="block" gutterBottom fontWeight={600}>
                <AdminPanelSettings sx={{ fontSize: 14, mr: 0.5, verticalAlign: 'middle' }} />
                Demo Credentials:
              </Typography>
              <Typography variant="caption" display="block">
                User: demo / demo123
              </Typography>
              <Typography variant="caption" display="block">
                Admin: admin / admin123
              </Typography>
            </Box>
          </CardContent>
        </StyledCard>
      </Container>
    </GradientBackground>
  );
}
