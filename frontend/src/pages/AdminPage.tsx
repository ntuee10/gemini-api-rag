/**
 * Admin Dashboard
 * File management, analytics, and system controls
 */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  Container,
  Paper,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Chip,
  Stack,
  Card,
  CardContent,
  Grid,
  LinearProgress,
  Alert,
  Snackbar,
} from '@mui/material';
import {
  Delete,
  CloudUpload,
  Refresh,
  ArrowBack,
  Assessment,
  Storage,
  Speed,
  CheckCircle,
} from '@mui/icons-material';
import { styled } from '@mui/material/styles';
import { apiClient, UploadedFile, QALog } from '@/api/client';

const StyledCard = styled(Card)(({ theme }) => ({
  height: '100%',
  background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  color: 'white',
}));

const StatValue = styled(Typography)(({ theme }) => ({
  fontSize: '2.5rem',
  fontWeight: 700,
  marginTop: theme.spacing(1),
}));

export default function AdminPage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [qaLogs, setQALogs] = useState<QALog[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [description, setDescription] = useState('');
  const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'success' as 'success' | 'error' });
  const [retraining, setRetraining] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [filesData, logsData] = await Promise.all([
        apiClient.listFiles(),
        apiClient.getQALogs(100),
      ]);
      setFiles(filesData);
      setQALogs(logsData);
    } catch (error) {
      showSnackbar('Failed to load data', 'error');
    } finally {
      setLoading(false);
    }
  };

  const showSnackbar = (message: string, severity: 'success' | 'error') => {
    setSnackbar({ open: true, message, severity });
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setLoading(true);
    try {
      await apiClient.uploadFile(selectedFile, description);
      showSnackbar('File uploaded successfully', 'success');
      setUploadDialogOpen(false);
      setSelectedFile(null);
      setDescription('');
      loadData();
    } catch (error) {
      showSnackbar('File upload failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (fileId: number) => {
    if (!confirm('Are you sure you want to delete this file?')) return;

    try {
      await apiClient.deleteFile(fileId);
      showSnackbar('File deleted successfully', 'success');
      loadData();
    } catch (error) {
      showSnackbar('File deletion failed', 'error');
    }
  };

  const handleRetrain = async () => {
    if (!confirm('Retrain the RAG system with all active files? This may take several minutes.')) return;

    setRetraining(true);
    try {
      await apiClient.retrainSystem();
      showSnackbar('System retrained successfully', 'success');
    } catch (error) {
      showSnackbar('Retraining failed', 'error');
    } finally {
      setRetraining(false);
    }
  };

  // Calculate statistics
  const totalQuestions = qaLogs.length;
  const gatedQuestions = qaLogs.filter((log) => log.was_gated).length;
  const avgResponseTime =
    qaLogs.length > 0
      ? 0 // Would need to store response times
      : 0;

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'grey.50' }}>
      {/* Header */}
      <AppBar position="static" sx={{ bgcolor: 'primary.main' }}>
        <Toolbar>
          <IconButton edge="start" color="inherit" onClick={() => navigate('/chat')}>
            <ArrowBack />
          </IconButton>
          <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700, ml: 2 }}>
            Admin Dashboard
          </Typography>
          <Button color="inherit" startIcon={<Refresh />} onClick={loadData}>
            Refresh
          </Button>
        </Toolbar>
      </AppBar>

      {loading && <LinearProgress />}

      <Container maxWidth="xl" sx={{ py: 4 }}>
        {/* Statistics */}
        <Grid container spacing={3} sx={{ mb: 4 }}>
          <Grid item xs={12} md={3}>
            <StyledCard>
              <CardContent>
                <Storage sx={{ fontSize: 40, opacity: 0.9 }} />
                <Typography variant="subtitle2" sx={{ mt: 1, opacity: 0.9 }}>
                  Total Files
                </Typography>
                <StatValue>{files.length}</StatValue>
              </CardContent>
            </StyledCard>
          </Grid>

          <Grid item xs={12} md={3}>
            <StyledCard>
              <CardContent>
                <Assessment sx={{ fontSize: 40, opacity: 0.9 }} />
                <Typography variant="subtitle2" sx={{ mt: 1, opacity: 0.9 }}>
                  Total Questions
                </Typography>
                <StatValue>{totalQuestions}</StatValue>
              </CardContent>
            </StyledCard>
          </Grid>

          <Grid item xs={12} md={3}>
            <StyledCard>
              <CardContent>
                <CheckCircle sx={{ fontSize: 40, opacity: 0.9 }} />
                <Typography variant="subtitle2" sx={{ mt: 1, opacity: 0.9 }}>
                  Success Rate
                </Typography>
                <StatValue>
                  {totalQuestions > 0
                    ? Math.round(((totalQuestions - gatedQuestions) / totalQuestions) * 100)
                    : 0}
                  %
                </StatValue>
              </CardContent>
            </StyledCard>
          </Grid>

          <Grid item xs={12} md={3}>
            <StyledCard>
              <CardContent>
                <Speed sx={{ fontSize: 40, opacity: 0.9 }} />
                <Typography variant="subtitle2" sx={{ mt: 1, opacity: 0.9 }}>
                  Gated Questions
                </Typography>
                <StatValue>{gatedQuestions}</StatValue>
              </CardContent>
            </StyledCard>
          </Grid>
        </Grid>

        {/* File Management */}
        <Paper sx={{ p: 3, mb: 4 }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 3 }}>
            <Typography variant="h6" fontWeight={600}>
              File Management
            </Typography>
            <Stack direction="row" spacing={2}>
              <Button
                variant="contained"
                startIcon={<CloudUpload />}
                onClick={() => setUploadDialogOpen(true)}
              >
                Upload File
              </Button>
              <Button
                variant="outlined"
                startIcon={<Refresh />}
                onClick={handleRetrain}
                disabled={retraining || files.length === 0}
              >
                {retraining ? 'Retraining...' : 'Retrain RAG'}
              </Button>
            </Stack>
          </Stack>

          {files.length === 0 ? (
            <Alert severity="info">No files uploaded yet. Upload files to build your knowledge base.</Alert>
          ) : (
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Filename</TableCell>
                    <TableCell>Size</TableCell>
                    <TableCell>Upload Date</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {files.map((file) => (
                    <TableRow key={file.id}>
                      <TableCell>{file.original_filename}</TableCell>
                      <TableCell>{(file.file_size / 1024).toFixed(2)} KB</TableCell>
                      <TableCell>{new Date(file.upload_date).toLocaleDateString()}</TableCell>
                      <TableCell>
                        <Chip
                          label={file.gemini_file_id ? 'Indexed' : 'Pending'}
                          color={file.gemini_file_id ? 'success' : 'warning'}
                          size="small"
                        />
                      </TableCell>
                      <TableCell>
                        <IconButton color="error" onClick={() => handleDelete(file.id)} size="small">
                          <Delete />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </Paper>

        {/* Q&A Logs */}
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" fontWeight={600} sx={{ mb: 3 }}>
            Recent Q&A Logs
          </Typography>

          {qaLogs.length === 0 ? (
            <Alert severity="info">No Q&A logs yet.</Alert>
          ) : (
            <TableContainer sx={{ maxHeight: 400 }}>
              <Table stickyHeader>
                <TableHead>
                  <TableRow>
                    <TableCell>Timestamp</TableCell>
                    <TableCell>Question</TableCell>
                    <TableCell>Mode</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Rating</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {qaLogs.map((log) => (
                    <TableRow key={log.id}>
                      <TableCell>{new Date(log.timestamp).toLocaleString()}</TableCell>
                      <TableCell sx={{ maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {log.question}
                      </TableCell>
                      <TableCell>
                        <Chip label={log.mode.toUpperCase()} size="small" />
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={log.was_gated ? 'Gated' : 'Success'}
                          color={log.was_gated ? 'error' : 'success'}
                          size="small"
                        />
                      </TableCell>
                      <TableCell>{log.feedback_rating ? `${log.feedback_rating}★` : '-'}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}
        </Paper>
      </Container>

      {/* Upload Dialog */}
      <Dialog open={uploadDialogOpen} onClose={() => setUploadDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Upload File</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <Button variant="outlined" component="label" startIcon={<CloudUpload />}>
              Select File
              <input type="file" hidden onChange={handleFileSelect} accept=".txt,.pdf,.docx,.md" />
            </Button>
            {selectedFile && (
              <Alert severity="success">Selected: {selectedFile.name}</Alert>
            )}
            <TextField
              fullWidth
              label="Description (optional)"
              multiline
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setUploadDialogOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={handleUpload}
            disabled={!selectedFile || loading}
          >
            Upload
          </Button>
        </DialogActions>
      </Dialog>

      {/* Snackbar */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={() => setSnackbar({ ...snackbar, open: false })}
      >
        <Alert severity={snackbar.severity} onClose={() => setSnackbar({ ...snackbar, open: false })}>
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}
