const PRESETS = [
  { label: "Short Summary", req: "Give a short summary of this video in 3-4 sentences." },
  { label: "Detailed Summary", req: "Give a detailed summary covering all important points from this video." },
  { label: "Exam Notes", req: "Create exam-ready notes from this video with important points, definitions, and concepts." },
  { label: "Key Points", req: "List the top 10 key points from this video as bullet points." },
  { label: "Timestamp Summary", req: "Give a timestamp-wise summary of this video with timecodes." },
  { label: "Explain Like Beginner", req: "Explain this video content like I am a complete beginner. Use simple language and analogies." },
  { label: "Hindi Summary", req: "Summarize this video in Hindi with key points." },
  { label: "Generate MCQs", req: "Generate 5 multiple choice questions with answers based on this video." },
  { label: "Create Blog", req: "Convert this video into a well-structured blog post with headings and paragraphs." },
];

document.addEventListener("DOMContentLoaded", () => {
  const urlInput = document.getElementById("ytUrl");
  const reqInput = document.getElementById("ytRequirement");
  const modelSelect = document.getElementById("ytModel");
  const aiModelSelect = document.getElementById("ytAiModel");
  const generateBtn = document.getElementById("ytGenerate");
  const presetsEl = document.getElementById("ytPresets");
  const resultEl = document.getElementById("ytResult");
  const errorEl = document.getElementById("ytError");
  const toastEl = document.getElementById("ytToast");

  const resultTitle = document.getElementById("ytResultTitle");
  const summaryText = document.getElementById("ytSummaryText");
  const keyPointsList = document.getElementById("ytKeyPoints");
  const timestampsList = document.getElementById("ytTimestamps");
  const fullContent = document.getElementById("ytFullContent");
  const fullToggle = document.getElementById("ytFullToggle");
  const framesSection = document.getElementById("ytFramesSection");
  const framesGrid = document.getElementById("ytFramesGrid");

  const modal = document.getElementById("ytModal");
  const modalBackdrop = document.getElementById("ytModalBackdrop");
  const modalPanel = document.getElementById("ytModalPanel");
  const modalImage = document.getElementById("ytModalImage");
  const modalTitle = document.getElementById("ytModalTitle");
  const modalDescription = document.getElementById("ytModalDescription");
  const modalTimestampBadge = document.getElementById("ytModalTimestampBadge");
  const modalCounter = document.getElementById("ytModalCounter");
  const modalClose = document.getElementById("ytModalClose");
  const modalPrev = document.getElementById("ytModalPrev");
  const modalNext = document.getElementById("ytModalNext");
  const modalYoutube = document.getElementById("ytModalYoutube");
  const modalDownload = document.getElementById("ytModalDownload");
  const modalShare = document.getElementById("ytModalShare");

  let lastData = null;
  let modalImages = [];
  let modalIndex = -1;
  let currentVideoId = "";

  function formatTime(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${String(s).padStart(2, "0")}`;
  }

  function extractVideoId(url) {
    const patterns = [
      /(?:v=|v\/|youtu\.be\/|\/embed\/|\/shorts\/)([A-Za-z0-9_-]{11})/,
      /^([A-Za-z0-9_-]{11})$/,
    ];
    for (const p of patterns) {
      const m = url.match(p);
      if (m) return m[1];
    }
    return "";
  }

  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    setTimeout(() => toastEl.classList.remove("show"), 3000);
  }

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.classList.add("visible");
  }

  function hideError() {
    errorEl.classList.remove("visible");
  }

  function openModal(index) {
    if (!modalImages.length || index < 0 || index >= modalImages.length) return;
    modalIndex = index;
    const item = modalImages[index];
    const label = formatTime(item.time);

    modalImage.src = item.image;
    modalTitle.textContent = `Key Moment at ${label}`;
    modalDescription.textContent = item.description || `Important scene from the video at ${label}.`;
    modalTimestampBadge.textContent = label;
    modalTimestampBadge.classList.remove("hidden");
    modalCounter.textContent = `${index + 1} / ${modalImages.length}`;
    modalYoutube.href = currentVideoId
      ? `https://www.youtube.com/watch?v=${currentVideoId}&t=${item.time}`
      : "#";

    modalPrev.style.display = modalImages.length > 1 ? "flex" : "none";
    modalNext.style.display = modalImages.length > 1 ? "flex" : "none";
    modalPrev.disabled = index === 0;
    modalNext.disabled = index === modalImages.length - 1;
    modalPrev.classList.toggle("opacity-30", index === 0);
    modalNext.classList.toggle("opacity-30", index === modalImages.length - 1);

    modal.classList.remove("closing");
    modal.classList.add("visible");
    document.body.style.overflow = "hidden";
  }

  function closeModal() {
    modal.classList.add("closing");
    setTimeout(() => {
      modal.classList.remove("visible", "closing");
      document.body.style.overflow = "";
    }, 250);
  }

  function navigateModal(direction) {
    const next = modalIndex + direction;
    if (next >= 0 && next < modalImages.length) {
      openModal(next);
    }
  }

  async function downloadModalImage() {
    if (modalIndex < 0 || !modalImages[modalIndex]) return;
    const item = modalImages[modalIndex];
    try {
      const res = await fetch(item.image);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `youtube-frame-${item.time}s.jpg`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch {
      showToast("Could not download image.");
    }
  }

  async function shareModalImage() {
    if (modalIndex < 0 || !modalImages[modalIndex]) return;
    const item = modalImages[modalIndex];
    try {
      const res = await fetch(item.image);
      const blob = await res.blob();
      const file = new File([blob], `youtube-frame-${item.time}s.jpg`, { type: "image/jpeg" });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: `Key Moment at ${formatTime(item.time)}` });
      } else {
        await navigator.clipboard.writeText(item.image);
        showToast("Image URL copied to clipboard!");
      }
    } catch {
      showToast("Could not share image.");
    }
  }

  function renderPresets() {
    PRESETS.forEach((p) => {
      const btn = document.createElement("button");
      btn.className = "yt-chip";
      btn.textContent = p.label;
      btn.addEventListener("click", () => {
        presetsEl.querySelectorAll(".yt-chip").forEach((c) => c.classList.remove("active"));
        btn.classList.add("active");
        reqInput.value = p.req;
      });
      presetsEl.appendChild(btn);
    });
  }
  renderPresets();

  generateBtn.addEventListener("click", async () => {
    const url = urlInput.value.trim();
    const requirement = reqInput.value.trim();
    const model = modelSelect.value;
    const aiModel = aiModelSelect.value;

    hideError();

    if (!url) {
      showError("Please enter a YouTube URL.");
      return;
    }
    if (!requirement) {
      showError("Please describe what you want from the summary.");
      return;
    }

    currentVideoId = extractVideoId(url);

    generateBtn.classList.add("loading");
    generateBtn.disabled = true;

    try {
      const data = await summarizeVideo(url, requirement, model, aiModel);
      lastData = data;
      displayResult(data);

      if (data.frame_timestamps && data.frame_timestamps.length > 0) {
        captureVideoFrames(url, data.frame_timestamps).then((images) => {
          if (images.length > 0) {
            data.frames = images;
            displayFrames(images);
          }
        }).catch((err) => {
          showToast("Could not capture key frames: " + (err.message || "unknown error"));
        });
      }
    } catch (err) {
      showError(err.message || "Something went wrong. Please try again.");
    } finally {
      generateBtn.classList.remove("loading");
      generateBtn.disabled = false;
    }
  });

  function displayResult(data) {
    resultTitle.textContent = data.title || "Summary";
    summaryText.textContent = data.summary || data.raw_summary;

    if (data.key_points && data.key_points.length > 0) {
      keyPointsList.innerHTML = data.key_points.map((p) => `<li>${p}</li>`).join("");
      document.getElementById("ytKeyPointsSection").style.display = "block";
    } else {
      document.getElementById("ytKeyPointsSection").style.display = "none";
    }

    if (data.timestamps && data.timestamps.length > 0) {
      timestampsList.innerHTML = data.timestamps.map((t) => `<li>${t}</li>`).join("");
      document.getElementById("ytTimestampsSection").style.display = "block";
    } else {
      document.getElementById("ytTimestampsSection").style.display = "none";
    }

    fullContent.textContent = data.raw_summary || data.summary || "";
    fullContent.classList.remove("open");

    resultEl.classList.add("visible");
    resultEl.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function displayFrames(images) {
    modalImages = images;
    framesGrid.innerHTML = images.map((img, i) => {
      const sec = img.time;
      const label = formatTime(sec);
      return `<div class="yt-frame-card" data-index="${i}"><img src="${img.image}" alt="Frame at ${label}" loading="lazy" onerror="this.style.display='none'" /><footer>${label}</footer></div>`;
    }).join("");

    framesGrid.querySelectorAll(".yt-frame-card").forEach((card) => {
      card.addEventListener("click", () => {
        const idx = parseInt(card.dataset.index, 10);
        openModal(idx);
      });
    });

    framesSection.style.display = "block";
  }

  modalClose.addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", closeModal);
  modalPrev.addEventListener("click", () => navigateModal(-1));
  modalNext.addEventListener("click", () => navigateModal(1));
  modalDownload.addEventListener("click", downloadModalImage);
  modalShare.addEventListener("click", shareModalImage);

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal.classList.contains("visible")) {
      closeModal();
    }
    if (modal.classList.contains("visible")) {
      if (e.key === "ArrowLeft") navigateModal(-1);
      if (e.key === "ArrowRight") navigateModal(1);
    }
  });

  document.getElementById("ytCopyBtn").addEventListener("click", () => {
    if (!lastData) return;
    const text = [
      `Title: ${lastData.title}`,
      "",
      lastData.summary || lastData.raw_summary,
    ].join("\n");
    navigator.clipboard.writeText(text).then(() => showToast("Copied to clipboard!"));
  });

  document.getElementById("ytCopyFullBtn").addEventListener("click", () => {
    if (!lastData) return;
    navigator.clipboard.writeText(lastData.raw_summary || lastData.summary || "").then(() => showToast("Full text copied!"));
  });

  document.getElementById("ytDownloadTxtBtn").addEventListener("click", () => {
    if (!lastData) return;
    downloadAsTxt(lastData);
  });

  document.getElementById("ytDownloadPdfBtn").addEventListener("click", () => {
    if (!lastData) return;
    downloadAsPdf(lastData);
  });

  fullToggle.addEventListener("click", () => {
    const open = fullContent.classList.toggle("open");
    fullToggle.textContent = open ? "Hide full response" : "Show full response";
  });

  urlInput.addEventListener("paste", () => setTimeout(hideError, 100));
  reqInput.addEventListener("input", () => hideError());
});
