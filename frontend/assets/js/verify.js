const params = new URLSearchParams(window.location.search);
const token = params.get('token');

async function verifyEmail() {
  const status = document.getElementById('status');
  const icon = document.getElementById('statusIcon');
  const action = document.getElementById('statusAction');
  if (!token) {
    status.textContent = 'We sent a verification link to your email. Open it to activate your account.';
    icon.textContent = '✉';
    return;
  }
  try {
    const res = await fetch(`http://localhost:8000/api/auth/verify-email?token=${token}`);
    const data = await res.json();
    status.textContent = data.message || data.detail || 'Verification failed';
    icon.textContent = res.ok ? '✓' : '!';
    action.style.display = 'inline-flex';
  } catch {
    status.textContent = 'We could not connect to the verification service. Please try again.';
    icon.textContent = '!';
  }
}

verifyEmail();
