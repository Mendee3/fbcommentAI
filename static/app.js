const summaryGrid = document.getElementById('summary-grid');
const postsNode = document.getElementById('posts');
const detailTitle = document.getElementById('detail-title');
const postDetail = document.getElementById('post-detail');
const dictionaryList = document.getElementById('dictionary-list');
const dictionaryForm = document.getElementById('dictionary-form');
const syncStatus = document.getElementById('sync-status');
const syncButton = document.getElementById('sync-button');
const refreshButton = document.getElementById('refresh-button');

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || 'Request failed');
  }
  return payload;
}

function renderSummary(summary) {
  const cards = [
    ['Tracked posts', summary.total_posts],
    ['Total reactions', summary.total_reactions],
    ['Total comments', summary.total_comments],
    ['Total shares', summary.total_shares],
  ];
  summaryGrid.innerHTML = cards.map(([label, value]) => `
    <article class="summary-card">
      <p class="eyebrow">${label}</p>
      <div class="value">${value ?? 0}</div>
      <p class="subtle">Latest snapshot: ${summary.latest_snapshot_at || 'not synced yet'}</p>
    </article>
  `).join('');
}

function renderPosts(posts) {
  if (!posts.length) {
    postsNode.innerHTML = '<div class="empty-state">No posts synced yet.</div>';
    return;
  }
  postsNode.innerHTML = posts.map((post) => `
    <article class="post-card" data-post-id="${post.id}">
      <p class="eyebrow">${post.media_type || 'unknown'}${post.source_team ? ` · ${post.source_team}` : ''}</p>
      <h3>${escapeHtml((post.message_text || 'Untitled post').slice(0, 100))}</h3>
      <div class="metrics">
        <span class="metric">Reactions ${post.total_reactions || 0}</span>
        <span class="metric">Comments ${post.comment_count || 0}</span>
        <span class="metric">Shares ${post.share_count || 0}</span>
        <span class="metric">Sentiment ${post.overall_sentiment || 'n/a'}</span>
      </div>
    </article>
  `).join('');
  postsNode.querySelectorAll('[data-post-id]').forEach((node) => {
    node.addEventListener('click', () => loadPostDetail(node.dataset.postId));
  });
}

function renderDictionary(entries) {
  if (!entries.length) {
    dictionaryList.innerHTML = '<div class="empty-state">No dictionary entries yet.</div>';
    return;
  }
  dictionaryList.innerHTML = entries.map((entry) => `
    <article class="entry">
      <div class="metrics">
        <span class="tag">${entry.entry_type}</span>
        ${entry.sentiment_override ? `<span class="tag">${entry.sentiment_override}</span>` : ''}
        ${entry.category_tag ? `<span class="tag">${entry.category_tag}</span>` : ''}
      </div>
      <p><strong>${escapeHtml(entry.source_phrase)}</strong></p>
      <p class="subtle">${escapeHtml(entry.normalized_value || 'No normalized value')}</p>
    </article>
  `).join('');
}

async function loadDashboard() {
  const [summary, posts, dictionary, sync] = await Promise.all([
    fetchJson('/api/dashboard/summary'),
    fetchJson('/api/posts'),
    fetchJson('/api/dictionary'),
    fetchJson('/api/sync/status'),
  ]);
  renderSummary(summary);
  renderPosts(posts);
  renderDictionary(dictionary);
  syncStatus.textContent = sync.enabled ? `Configured · refresh ${sync.interval_seconds}s` : 'Meta credentials missing';
}

async function loadPostDetail(postId) {
  detailTitle.textContent = `Post #${postId}`;
  postDetail.innerHTML = 'Loading...';
  const [post, comments, analysis] = await Promise.all([
    fetchJson(`/api/posts/${postId}`),
    fetchJson(`/api/posts/${postId}/comments`),
    fetch(`/api/posts/${postId}/analysis`).then(async (response) => {
      if (response.status === 404) {
        return null;
      }
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.error || 'Failed to load analysis');
      }
      return payload;
    }),
  ]);

  postDetail.innerHTML = `
    <div>
      <p>${escapeHtml(post.message_text || 'No message text')}</p>
      <div class="metrics">
        <span class="metric">Likes ${post.like_count || 0}</span>
        <span class="metric">Love ${post.love_count || 0}</span>
        <span class="metric">Wow ${post.wow_count || 0}</span>
        <span class="metric">Haha ${post.haha_count || 0}</span>
        <span class="metric">Sad ${post.sad_count || 0}</span>
        <span class="metric">Angry ${post.angry_count || 0}</span>
        <span class="metric">Care ${post.care_count || 0}</span>
        <span class="metric">Shares ${post.share_count || 0}</span>
      </div>
    </div>
    <div>
      <p class="eyebrow">AI analysis</p>
      <p>${escapeHtml(analysis?.summary_text || 'No AI summary generated yet.')}</p>
      <div class="metrics">
        <span class="metric">Text quality ${analysis?.text_quality_score ?? 'n/a'}</span>
        <span class="metric">Image quality ${analysis?.image_quality_score ?? 'n/a'}</span>
        <span class="metric">Video quality ${analysis?.video_quality_score ?? 'n/a'}</span>
      </div>
    </div>
    <div>
      <p class="eyebrow">Comments</p>
      ${(comments.length ? comments : [{ author_name: 'System', message_text: 'No comments synced yet.' }]).map((comment) => `
        <div class="comment">
          <strong>${escapeHtml(comment.author_name || 'Unknown')}</strong>
          <p>${escapeHtml(comment.message_text || '')}</p>
        </div>
      `).join('')}
    </div>
  `;
}

dictionaryForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(dictionaryForm);
  const payload = Object.fromEntries(formData.entries());
  await fetchJson('/api/dictionary', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  dictionaryForm.reset();
  loadDashboard();
});

syncButton.addEventListener('click', async () => {
  syncButton.disabled = true;
  try {
    await fetchJson('/api/sync/run', { method: 'POST' });
    await loadDashboard();
  } catch (error) {
    alert(error.message);
  } finally {
    syncButton.disabled = false;
  }
});

refreshButton.addEventListener('click', () => loadDashboard());

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

loadDashboard().catch((error) => {
  summaryGrid.innerHTML = `<article class="summary-card"><p class="eyebrow">Error</p><div class="value">API</div><p>${escapeHtml(error.message)}</p></article>`;
});
