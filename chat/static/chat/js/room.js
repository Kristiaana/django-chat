const data = JSON.parse(document.getElementById('chat-data').textContent);
const me = data.username;

const feed = document.getElementById('feed');
const list = document.getElementById('messages');
const empty = document.getElementById('empty');
const input = document.getElementById('input');
const sendBtn = document.getElementById('send');
const form = document.getElementById('composer');
const conn = document.getElementById('conn');
const connText = document.getElementById('conn-text');
const typingBox = document.getElementById('typing');
const roomList = document.getElementById('room-list');

let socket;
let users = [];
const sending = {}; // ziņas, kas vēl nav atnākušas atpakaļ no servera

const colors = ['#1f4e8c', '#2a6f97', '#3d5a80', '#5c4d7d', '#2d6a4f', '#8a5a44', '#6c757d'];

function avatarColor(name) {
  let sum = 0;
  for (const c of name) sum += c.charCodeAt(0);
  return colors[sum % colors.length];
}

function setAvatar(el, name) {
  el.textContent = name[0].toUpperCase();
  el.style.background = avatarColor(name);
}

function scrollDown() {
  feed.scrollTop = feed.scrollHeight;
}

function showMessage(msg, animate) {
  const li = document.createElement('li');
  li.className = 'msg';
  if (animate) li.classList.add('enter');
  li.dataset.author = msg.username;
  li.innerHTML = `
    <div class="avatar"></div>
    <div class="msg-body">
      <div class="msg-head"><span class="author"></span><time></time><span class="state"></span></div>
      <div class="msg-text"></div>
    </div>`;
  setAvatar(li.querySelector('.avatar'), msg.username);
  li.querySelector('.author').textContent = msg.username;
  li.querySelector('time').textContent = msg.time;
  li.querySelector('.msg-text').textContent = msg.content;

  // ja iepriekšējo ziņu rakstīja tas pats cilvēks, vārdu otrreiz nerādām
  const prev = list.lastElementChild;
  if (prev && prev.dataset.author === msg.username) li.classList.add('cont');

  list.appendChild(li);
  removeOld();
  empty.hidden = true;
  scrollDown();
  return li;
}

// serverī vecās ziņas jau ir izdzēstas, te noņemam tās arī no ekrāna
function removeOld() {
  const msgs = list.querySelectorAll('.msg');
  for (let i = 0; i < msgs.length - data.maxMessages; i++) {
    msgs[i].remove();
  }
  if (list.firstElementChild) list.firstElementChild.classList.remove('cont');
}

function sendMessage(text) {
  const id = Date.now().toString();
  const time = new Date().toLocaleTimeString('lv-LV', { hour: '2-digit', minute: '2-digit' });
  const li = showMessage({ username: me, content: text, time: time }, true);
  li.classList.add('pending');
  li.querySelector('.state').textContent = 'Sūta...';
  sending[id] = li;
  socket.send(JSON.stringify({ type: 'message', text: text, client_id: id }));
}

function markSent(li) {
  li.classList.remove('pending');
  const state = li.querySelector('.state');
  state.textContent = 'Nosūtīts ✓';
  setTimeout(() => { state.style.opacity = 0; }, 2000);
}

const typing = {};

function setTyping(name, isTyping) {
  clearTimeout(typing[name]);
  if (isTyping) {
    // ja ilgi nekas nenāk, paslēpjam
    typing[name] = setTimeout(() => setTyping(name, false), 4000);
  } else {
    delete typing[name];
  }
  const names = Object.keys(typing);
  document.getElementById('typing-text').textContent = names.join(', ') + ' raksta';
  typingBox.classList.toggle('show', names.length > 0);
}

// neizlasītās ziņas glabājam localStorage, lai tās nepazustu, pārejot uz citu istabu
function getUnread() {
  return JSON.parse(localStorage.getItem('unread') || '{}');
}

function showUnread() {
  const unread = getUnread();
  for (const li of roomList.children) {
    const count = unread[li.dataset.slug] || 0;
    const badge = li.querySelector('.badge');
    badge.textContent = count;
    badge.hidden = count === 0;
    li.classList.toggle('unread', count > 0);
  }
}

function addUnread(slug) {
  const unread = getUnread();
  unread[slug] = (unread[slug] || 0) + 1;
  localStorage.setItem('unread', JSON.stringify(unread));
  showUnread();
}

function addRoom(room) {
  if (roomList.querySelector(`[data-slug="${room.slug}"]`)) return;
  const li = document.createElement('li');
  li.dataset.slug = room.slug;
  li.className = 'added';
  li.innerHTML = `<a href="${room.url}"><span class="hash">#</span><span class="room-name"></span><span class="badge" hidden></span></a>`;
  li.querySelector('.room-name').textContent = room.name;
  roomList.appendChild(li);
}

function setStatus(status) {
  conn.dataset.state = status;
  if (status === 'online') {
    connText.textContent = `Tiešsaistē · ${users.length} ${users.length === 1 ? 'dalībnieks' : 'dalībnieki'}`;
    conn.title = users.join(', ');
  } else if (status === 'connecting') {
    connText.textContent = 'Savienojas...';
  } else {
    connText.textContent = 'Savienojums pārtrūka, mēģina vēlreiz...';
  }
  input.disabled = status !== 'online';
  sendBtn.disabled = status !== 'online';
}

function connect() {
  setStatus('connecting');
  socket = new WebSocket(`ws://${location.host}/ws/room/${data.slug}/`);

  socket.onclose = () => {
    setStatus('offline');
    setTimeout(connect, 2000);
  };

  socket.onmessage = (e) => {
    const event = JSON.parse(e.data);

    if (event.type === 'message') {
      setTyping(event.message.username, false);
      if (sending[event.client_id]) {
        markSent(sending[event.client_id]);
        delete sending[event.client_id];
      } else {
        showMessage(event.message, true);
      }
    } else if (event.type === 'typing') {
      setTyping(event.username, event.typing);
    } else if (event.type === 'users') {
      const justConnected = conn.dataset.state !== 'online';
      users = event.users;
      setStatus('online');
      if (justConnected) input.focus();
    } else if (event.type === 'room_activity' && event.slug !== data.slug) {
      addUnread(event.slug);
    } else if (event.type === 'room_created') {
      addRoom(event.room);
    }
  };
}

// "raksta..." sūtam tikai vienreiz, un pēc 2s klusuma nosūtam, ka beidza
let isTyping = false;
let typingTimer;

function stopTyping() {
  clearTimeout(typingTimer);
  if (isTyping) socket.send(JSON.stringify({ type: 'typing', typing: false }));
  isTyping = false;
}

input.addEventListener('input', () => {
  input.style.height = 'auto';
  input.style.height = input.scrollHeight + 2 + 'px';

  if (!isTyping) {
    socket.send(JSON.stringify({ type: 'typing', typing: true }));
    isTyping = true;
  }
  clearTimeout(typingTimer);
  typingTimer = setTimeout(stopTyping, 2000);
});

input.addEventListener('keydown', (e) => {
  // Enter sūta, Shift+Enter jauna rinda
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

form.addEventListener('submit', (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  stopTyping();
  sendMessage(text);
  input.value = '';
  input.style.height = 'auto';
});

// + poga jaunai istabai
const newRoom = document.getElementById('new-room');
const newRoomBtn = document.getElementById('new-room-toggle');
newRoomBtn.addEventListener('click', () => {
  newRoom.classList.toggle('open');
  newRoomBtn.classList.toggle('open');
  if (newRoom.classList.contains('open')) newRoom.querySelector('input[name=name]').focus();
});

// telefonā sānjosla
const sidebar = document.getElementById('sidebar');
document.getElementById('menu-toggle').addEventListener('click', () => sidebar.classList.add('open'));
document.getElementById('sidebar-backdrop').addEventListener('click', () => sidebar.classList.remove('open'));

// vārda logs
const modal = document.getElementById('name-modal');
const changeName = document.getElementById('change-name');
const cancelName = document.getElementById('name-cancel');
if (changeName) {
  changeName.addEventListener('click', () => {
    modal.classList.add('open');
    modal.querySelector('input[name=username]').select();
  });
}
if (cancelName) {
  cancelName.addEventListener('click', () => modal.classList.remove('open'));
}

// sākums
document.querySelectorAll('.avatar[data-name]').forEach((el) => setAvatar(el, el.dataset.name));

const unread = getUnread();
delete unread[data.slug];
localStorage.setItem('unread', JSON.stringify(unread));
showUnread();

data.messages.forEach((msg) => showMessage(msg, false));
empty.hidden = data.messages.length > 0;

if (me) {
  connect();
} else {
  connText.textContent = 'Ievadi vārdu, lai pievienotos';
  modal.querySelector('input[name=username]').focus();
}
