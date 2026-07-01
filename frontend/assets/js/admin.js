const token = localStorage.getItem('token');
const API_URL = 'http://localhost:8000/api/admin';

async function loadAdmin() {
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  const res = await fetch(`${API_URL}/stats`, { headers });
  const stats = await res.json();
  document.getElementById('adminStats').innerHTML = `
    <div class="admin-stat"><span>Total users</span><strong>${stats.users ?? 0}</strong></div>
    <div class="admin-stat"><span>Verified users</span><strong>${stats.verified ?? 0}</strong></div>
    <div class="admin-stat"><span>Awaiting verification</span><strong>${stats.unverified ?? 0}</strong></div>
    <div class="admin-stat"><span>API requests</span><strong>${stats.api_usage ?? 0}</strong></div>
  `;
  const usersRes = await fetch(`${API_URL}/users`, { headers });
  const users = await usersRes.json();
  const list = document.getElementById('usersList');
  list.innerHTML = users.map((u) => `
    <div class="user-row">
      <span>${u.email}</span>
      <span class="badge ${u.is_verified ? '' : 'off'}">${u.is_verified ? 'Verified' : 'Unverified'}</span>
      <span class="badge ${u.is_active ? '' : 'off'}">${u.is_active ? 'Active' : 'Disabled'}</span>
    </div>`).join('');
}

loadAdmin().catch(() => {
  document.getElementById('adminStats').innerHTML = '<div class="admin-stat"><span>Unable to load dashboard</span><strong>!</strong></div>';
  document.getElementById('usersList').innerHTML = '<div class="user-row"><span>Please check the API connection and admin permissions.</span></div>';
});
