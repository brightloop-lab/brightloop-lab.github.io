'use strict';

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const PORT = Number(process.env.PORT) || 3000;
const HOST = process.env.HOST || '127.0.0.1';
const GEMINI_API_KEY = (process.env.GEMINI_API_KEY || '').trim();
const GEMINI_MODEL = (process.env.GEMINI_MODEL || 'gemini-2.5-flash').trim();

const PUBLIC_DIR = path.join(__dirname, 'public');
const KNOWLEDGE_PATH = path.join(__dirname, 'knowledge.md');
const MAX_BODY_BYTES = 64 * 1024;

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
};

const STOP_WORDS = new Set([
  'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'can', 'do', 'does', 'for',
  'from', 'get', 'have', 'how', 'i', 'in', 'is', 'it', 'me', 'my', 'of', 'on',
  'or', 'our', 'please', 'tell', 'that', 'the', 'their', 'they', 'this', 'to',
  'us', 'we', 'what', 'when', 'where', 'which', 'who', 'will', 'with', 'you', 'your',
]);

const SYNONYMS = {
  ship: ['shipping', 'delivery', 'deliver', 'mail', 'international', 'express', 'track', 'tracking'],
  return: ['returns', 'refund', 'refunds', 'exchange', 'damaged', 'broken', 'replace', 'replacement'],
  subscribe: ['subscription', 'subscriptions', 'recurring', 'pause', 'cancel', 'skip', 'monthly', 'weekly'],
  coffee: ['roast', 'roasts', 'bean', 'beans', 'grind', 'decaf', 'espresso', 'fresh', 'price', 'cost', 'bag'],
  brew: ['brewing', 'ratio', 'water', 'temperature', 'pour', 'v60', 'french', 'press', 'store', 'storage'],
  wholesale: ['office', 'bulk', 'cafe', 'business', 'sample', 'tasting'],
  hours: ['open', 'closed', 'support', 'contact', 'time', 'monday', 'weekend'],
};

function loadKnowledge() {
  return fs.readFileSync(KNOWLEDGE_PATH, 'utf8');
}

function parseKnowledgeSections(markdown) {
  const parts = markdown.split(/^##\s+/m).slice(1);
  return parts.map((chunk) => {
    const lines = chunk.trim().split('\n');
    const title = lines[0].trim();
    const body = lines.slice(1).join('\n').trim();
    const bullets = body
      .split('\n')
      .map((l) => l.trim())
      .filter((l) => l.startsWith('-'));
    return { title, body, bullets };
  });
}

function tokenize(text) {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, ' ')
    .split(/\s+/)
    .filter((w) => w.length > 1 && !STOP_WORDS.has(w));
}

function expandTokens(tokens) {
  const expanded = new Set(tokens);
  for (const token of tokens) {
    for (const [root, group] of Object.entries(SYNONYMS)) {
      if (token === root || group.includes(token)) {
        expanded.add(root);
        for (const item of group) expanded.add(item);
      }
    }
  }
  return expanded;
}

function answerInMockMode(message, sections) {
  const trimmed = message.trim();
  const lower = trimmed.toLowerCase();

  if (/^(hi|hello|hey|good\s+(morning|afternoon|evening)|greetings)\b/.test(lower) && trimmed.length < 40) {
    const topics = sections.map((s) => s.title).join(', ');
    return {
      reply: `Hello! I'm the NordicRoast demo assistant (running in local Mock Mode without an API key). Ask me about: ${topics}.`,
      matchedTopics: [],
    };
  }

  const queryTokens = tokenize(trimmed);
  const expandedTokens = expandTokens(queryTokens);

  const scored = sections
    .map((section) => {
      const titleLower = section.title.toLowerCase();
      const bodyLower = section.body.toLowerCase();
      let score = 0;

      for (const token of queryTokens) {
        if (titleLower.includes(token)) score += 6;
        if (bodyLower.includes(token)) score += 3;
      }
      for (const token of expandedTokens) {
        if (titleLower.includes(token)) score += 2;
        if (bodyLower.includes(token)) score += 1;
      }

      // Score individual bullets so we can surface the most relevant lines
      const scoredBullets = section.bullets
        .map((line) => {
          const l = line.toLowerCase();
          let bScore = 0;
          for (const token of queryTokens) {
            if (l.includes(token)) bScore += 4;
          }
          for (const token of expandedTokens) {
            if (l.includes(token)) bScore += 1;
          }
          return { line, bScore };
        })
        .sort((a, b) => b.bScore - a.bScore);

      return { section, score, scoredBullets };
    })
    .filter((item) => item.score > 0)
    .sort((a, b) => b.score - a.score);

  if (scored.length === 0) {
    const topicList = sections.map((s) => `• ${s.title}`).join('\n');
    return {
      reply:
        `I couldn't find an exact match for that in our FAQ knowledge base. Here are the topics I can help with:\n${topicList}\n\n(Tip: Set GEMINI_API_KEY on the server to enable full Gemini AI answers.)`,
      matchedTopics: [],
    };
  }

  const top = scored[0];
  const bestBullets = top.scoredBullets
    .filter((b) => b.bScore > 0)
    .slice(0, 3)
    .map((b) => b.line.replace(/\*\*/g, ''));

  const fallbackBullets = top.section.bullets.slice(0, 3).map((l) => l.replace(/\*\*/g, ''));
  const linesToShow = bestBullets.length > 0 ? bestBullets : fallbackBullets;

  const reply = [
    `Based on our ${top.section.title} guide:`,
    ...linesToShow,
  ].join('\n');

  return {
    reply,
    matchedTopics: scored.slice(0, 2).map((s) => s.section.title),
  };
}

async function answerWithGemini(message, knowledgeText) {
  const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(GEMINI_MODEL)}:generateContent`;

  const systemPrompt = [
    'You are a helpful, concise website support assistant for NordicRoast Coffee & Gear (a fictional demo shop built by Brightloop Labs).',
    'Answer the user strictly using the Knowledge Base below.',
    'If the answer is not in the Knowledge Base, politely say you do not have that information and suggest contacting support via the website support portal.',
    'Keep answers clear, friendly, and under 120 words unless a list is needed.',
    '',
    '=== KNOWLEDGE BASE ===',
    knowledgeText,
  ].join('\n');

  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'x-goog-api-key': GEMINI_API_KEY,
    },
    body: JSON.stringify({
      system_instruction: {
        parts: [{ text: systemPrompt }],
      },
      contents: [
        {
          role: 'user',
          parts: [{ text: message }],
        },
      ],
      generationConfig: {
        temperature: 0.3,
        maxOutputTokens: 350,
      },
    }),
  });

  if (!response.ok) {
    const errText = await response.text().catch(() => '');
    throw new Error(`Gemini API HTTP ${response.status}: ${errText.slice(0, 200)}`);
  }

  const data = await response.json();
  const reply = data?.candidates?.[0]?.content?.parts
    ?.map((p) => p.text || '')
    .join('')
    .trim();

  if (!reply) {
    throw new Error('Gemini API returned an empty response.');
  }

  return reply;
}

function sendJson(res, statusCode, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let total = 0;
    const chunks = [];
    req.on('data', (chunk) => {
      total += chunk.length;
      if (total > MAX_BODY_BYTES) {
        reject(new Error('PAYLOAD_TOO_LARGE'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      try {
        const raw = Buffer.concat(chunks).toString('utf8');
        resolve(raw ? JSON.parse(raw) : {});
      } catch {
        reject(new Error('INVALID_JSON'));
      }
    });
    req.on('error', reject);
  });
}

function serveStatic(reqPath, res) {
  const safePath = reqPath === '/' ? '/index.html' : reqPath;
  const resolved = path.resolve(PUBLIC_DIR, `.${safePath}`);

  if (!resolved.startsWith(PUBLIC_DIR + path.sep) && resolved !== PUBLIC_DIR) {
    res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Forbidden');
    return;
  }

  fs.stat(resolved, (err, stats) => {
    if (err || !stats.isFile()) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not Found');
      return;
    }

    const ext = path.extname(resolved).toLowerCase();
    const contentType = MIME_TYPES[ext] || 'application/octet-stream';
    res.writeHead(200, { 'Content-Type': contentType });
    fs.createReadStream(resolved).pipe(res);
  });
}

const knowledgeText = loadKnowledge();
const knowledgeSections = parseKnowledgeSections(knowledgeText);

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);

  if (req.method === 'GET' && url.pathname === '/api/health') {
    sendJson(res, 200, {
      ok: true,
      mode: GEMINI_API_KEY ? 'gemini' : 'mock',
      model: GEMINI_API_KEY ? GEMINI_MODEL : 'local-keyword-matcher',
      topics: knowledgeSections.map((s) => s.title),
    });
    return;
  }

  if (req.method === 'POST' && url.pathname === '/api/chat') {
    let body;
    try {
      body = await readJsonBody(req);
    } catch (err) {
      const status = err.message === 'PAYLOAD_TOO_LARGE' ? 413 : 400;
      sendJson(res, status, { error: 'Please send a valid JSON body with a "message" field.' });
      return;
    }

    const message = typeof body.message === 'string' ? body.message.trim() : '';
    if (!message) {
      sendJson(res, 400, { error: 'Message cannot be empty.' });
      return;
    }
    if (message.length > 1000) {
      sendJson(res, 400, { error: 'Message is too long (max 1000 characters).' });
      return;
    }

    if (GEMINI_API_KEY) {
      try {
        const reply = await answerWithGemini(message, knowledgeText);
        sendJson(res, 200, {
          reply,
          mode: 'gemini',
          model: GEMINI_MODEL,
        });
        return;
      } catch (err) {
        console.error('[Gemini API error]', err.message);
        const fallback = answerInMockMode(message, knowledgeSections);
        sendJson(res, 200, {
          reply: `${fallback.reply}\n\n(Note: Live Gemini request failed, so a local FAQ fallback was returned.)`,
          mode: 'mock-fallback',
          matchedTopics: fallback.matchedTopics,
        });
        return;
      }
    }

    const result = answerInMockMode(message, knowledgeSections);
    sendJson(res, 200, {
      reply: result.reply,
      mode: 'mock',
      matchedTopics: result.matchedTopics,
    });
    return;
  }

  if (req.method === 'GET' || req.method === 'HEAD') {
    serveStatic(url.pathname, res);
    return;
  }

  res.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end('Method Not Allowed');
});

server.listen(PORT, HOST, () => {
  const modeLabel = GEMINI_API_KEY
    ? `LIVE GEMINI (${GEMINI_MODEL})`
    : 'MOCK MODE (set GEMINI_API_KEY to enable live Gemini)';
  console.log(`Brightloop Labs AI Chatbot Demo running at http://${HOST}:${PORT}`);
  console.log(`Mode: ${modeLabel}`);
});
