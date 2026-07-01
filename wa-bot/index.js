const { Client, LocalAuth, MessageMedia } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
const path = require('path');
const fs = require('fs');
require('dotenv').config();

const RAG_API = process.env.RAG_API_URL || 'http://127.0.0.1:8000';
const OUTPUT_DIR = path.resolve(process.env.OUTPUT_DIR || '../rag-backend/output');
const ALLOWED_CHATS = (process.env.ALLOWED_CHATS || '').split(',').map(s => s.trim()).filter(Boolean);

const client = new Client({
  authStrategy: new LocalAuth({ clientId: 'quizprep' }),
  puppeteer: {
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
  }
});

function helpText() {
  return `📚 *QuizPrep Bot*\n\n` +
    `Usage:\n` +
    '`/quiz <course> "<topic>"`\n\n' +
    `Examples:\n` +
    '• `/quiz la "eigenvalues"`\n' +
    '• `/quiz dsa "binary search tree"`\n' +
    '• `/quiz toa "finite automata"`\n' +
    '• `/quiz coal "8086 registers"`\n' +
    '• `/quiz ds "mathematical induction"`\n\n' +
    `Courses: *coal, ds, dsa, elective, la, notes, toa*`;
}

function parseCommand(body) {
  const trimmed = body.trim();
  if (/^\/quiz\s+help$/i.test(trimmed) || /^\/quiz$/i.test(trimmed)) return { help: true };
  const quoted = trimmed.match(/^\/quiz\s+(\S+)\s+"([^"]+)"\s*$/i);
  if (quoted) return { course_alias: quoted[1].toLowerCase(), topic: quoted[2].trim() };
  const unquoted = trimmed.match(/^\/quiz\s+(\S+)\s+(.+)$/i);
  if (unquoted) return { course_alias: unquoted[1].toLowerCase(), topic: unquoted[2].trim() };
  return null;
}

async function isAllowedChat(msg) {
  if (!ALLOWED_CHATS.length) return true;
  const chat = await msg.getChat();
  return ALLOWED_CHATS.includes(chat.name) || ALLOWED_CHATS.includes(chat.id._serialized);
}

client.on('qr', qr => {
  console.log('\nScan this QR with WhatsApp > Linked devices:\n');
  qrcode.generate(qr, { small: true });
});

client.on('ready', () => console.log('✅ QuizPrep WhatsApp bot is ready.'));
client.on('authenticated', () => console.log('✅ WhatsApp authenticated.'));
client.on('auth_failure', msg => console.error('❌ Auth failure:', msg));
client.on('disconnected', reason => console.error('❌ WhatsApp disconnected:', reason));

client.on('message', async msg => {
  const body = (msg.body || '').trim();
  if (!body.toLowerCase().startsWith('/quiz')) return;
  if (!(await isAllowedChat(msg))) return;

  const parsed = parseCommand(body);
  if (!parsed || parsed.help) {
    await msg.reply(helpText());
    return;
  }

  await msg.reply(`⏳ Generating *${parsed.topic}* for *${parsed.course_alias.toUpperCase()}*...\nPlease wait 30–90 seconds.`);

  try {
    const res = await axios.post(`${RAG_API}/generate`, parsed, { timeout: 180000 });
    const filename = res.data.filename;
    const fullPath = path.join(OUTPUT_DIR, filename);
    if (!fs.existsSync(fullPath)) {
      await msg.reply('❌ Document generated but file was not found on server. Check OUTPUT_DIR.');
      return;
    }
    const media = MessageMedia.fromFilePath(fullPath);
    await msg.reply(media, undefined, {
      caption: `✅ *Prep Ready*\n📘 ${parsed.topic}\n📚 ${res.data.course.toUpperCase()}`
    });
  } catch (err) {
    console.error(err.response?.data || err.message);
    const detail = err.response?.data?.detail;
    if (detail) await msg.reply(`❌ ${detail}`);
    else if (err.code === 'ECONNREFUSED') await msg.reply('❌ Backend API is not running. Start FastAPI first.');
    else await msg.reply('❌ Failed to generate document. Check server logs.');
  }
});

client.initialize();
