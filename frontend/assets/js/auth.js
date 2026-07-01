const API_URL = 'http://localhost:8000/api/auth';

function saveToken(token) {
  localStorage.setItem('token', token);
  localStorage.removeItem('guestMessages');
  localStorage.removeItem('guestMessagesUsed');
}

function getToken() {
  return localStorage.getItem('token');
}

async function login(email, password, otpCode = '') {
  const res = await fetch(`${API_URL}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, otp_code: otpCode || null })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Login failed');
  if (data.requires_2fa) return data;
  saveToken(data.access_token);
  window.location.href = 'chat.html';
  return data;
}

async function signup(name, email, password) {
  const res = await fetch(`${API_URL}/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, email, password })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Signup failed');
  saveToken(data.access_token);
  window.location.href = data.requires_verification ? 'verify-email.html' : 'chat.html';
}

if (document.getElementById('loginForm')) {
  document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const twoFactorField = document.getElementById('twoFactorLoginField');
    const otpInput = document.getElementById('otpCode');
    try {
      const data = await login(email, password, otpInput?.value.trim());
      if (data?.requires_2fa) {
        twoFactorField.style.display = 'block';
        otpInput.required = true;
        otpInput.focus();
      }
    } catch (err) { alert(err.message); }
  });
}

if (document.getElementById('signupForm')) {
  document.getElementById('signupForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const name = document.getElementById('name').value;
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    try { await signup(name, email, password); } catch (err) { alert(err.message); }
  });
}

if (document.getElementById('googleLoginBtn')) {
  document.getElementById('googleLoginBtn').addEventListener('click', async () => {
    try {
      const res = await fetch(`${API_URL}/google`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Google login is not configured');
      window.location.href = data.auth_url;
    } catch (err) {
      alert(err.message);
    }
  });
}

if (document.getElementById('forgotPasswordForm')) {
  document.getElementById('forgotPasswordForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const status = document.getElementById('formStatus');
    status.textContent = 'Sending your reset link…';
    try {
      const res = await fetch(`${API_URL}/forgot-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: document.getElementById('email').value })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Unable to send reset link');
      if (data.reset_link) {
        status.innerHTML = `${data.message || 'Use this reset link.'}<br><a class="subtle-link" href="${data.reset_link}">Open reset link</a><br><small>Code: ${data.reset_code}</small>`;
      } else {
        status.textContent = data.message || 'Reset link sent. Check your email.';
      }
    } catch (err) {
      status.textContent = err.message;
    }
  });
}

if (document.getElementById('resetPasswordForm')) {
  document.getElementById('resetPasswordForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const status = document.getElementById('formStatus');
    const token = new URLSearchParams(location.search).get('token');
    if (!token) {
      status.textContent = 'This reset link is missing its security token.';
      return;
    }
    status.textContent = 'Updating your password…';
    try {
      const res = await fetch(`${API_URL}/reset-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, new_password: document.getElementById('newPassword').value })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Unable to update password');
      status.innerHTML = 'Password updated. <a class="subtle-link" href="login.html">Log in now</a>.';
    } catch (err) {
      status.textContent = err.message;
    }
  });
}
