const express = require('express');
const multer = require('multer');
const FormData = require('form-data');
const axios = require('axios');
const fs = require('fs');
const os = require('os');
const path = require('path');

const router = express.Router();
const upload = multer({ dest: os.tmpdir() });

const AI_URL = () => process.env.AI_ENGINE_URL || 'http://localhost:8000';

router.post('/upload', upload.single('file'), async (req, res) => {
  if (!req.file) {
    return res.status(400).json({ error: 'No file uploaded' });
  }

  const tmpPath = req.file.path;
  try {
    const form = new FormData();
    form.append('file', fs.createReadStream(tmpPath), {
      filename: req.file.originalname,
      contentType: 'application/pdf',
    });

    const response = await axios.post(`${AI_URL()}/upload`, form, {
      headers: form.getHeaders(),
      maxContentLength: Infinity,
      maxBodyLength: Infinity,
      timeout: 90_000,
    });

    res.json(response.data);
  } catch (err) {
    const detail = err.response?.data?.detail || err.message;
    res.status(err.response?.status || 500).json({ error: detail });
  } finally {
    fs.unlink(tmpPath, () => {});
  }
});

router.post('/query', async (req, res) => {
  const { session_id, query } = req.body;
  if (!session_id || !query) {
    return res.status(400).json({ error: 'session_id and query are required' });
  }

  try {
    const response = await axios.post(
      `${AI_URL()}/query`,
      { session_id, query },
      { timeout: 30_000 },
    );
    res.json(response.data);
  } catch (err) {
    const detail = err.response?.data?.detail || err.message;
    res.status(err.response?.status || 500).json({ error: detail });
  }
});

router.get('/health', async (_req, res) => {
  try {
    const response = await axios.get(`${AI_URL()}/health`, { timeout: 5_000 });
    res.json(response.data);
  } catch {
    res.status(503).json({ status: 'ai_engine_unavailable' });
  }
});

module.exports = router;
