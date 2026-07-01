function downloadAsTxt(data) {
  const lines = [
    `Title: ${data.title}`,
    "",
    "=== SUMMARY ===",
    data.summary,
    "",
  ];

  if (data.key_points && data.key_points.length > 0) {
    lines.push("=== KEY POINTS ===");
    data.key_points.forEach((p) => lines.push(`- ${p}`));
    lines.push("");
  }

  if (data.timestamps && data.timestamps.length > 0) {
    lines.push("=== TIMESTAMPS ===");
    data.timestamps.forEach((t) => lines.push(t));
    lines.push("");
  }

  if (data.raw_summary) {
    lines.push("=== FULL RESPONSE ===");
    lines.push(data.raw_summary);
  }

  const blob = new Blob([lines.join("\n")], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "youtube-summary.txt";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function downloadAsPdf(data) {
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF();
  let y = 20;

  doc.setFontSize(16);
  doc.text("YouTube Summary", 20, y);
  y += 10;

  doc.setFontSize(11);
  doc.text(`Title: ${data.title}`, 20, y);
  y += 8;

  doc.setFontSize(13);
  doc.text("Summary", 20, y);
  y += 8;
  doc.setFontSize(10);
  const summaryLines = doc.splitTextToSize(data.summary || "", 170);
  doc.text(summaryLines, 20, y);
  y += summaryLines.length * 5 + 6;

  if (data.key_points && data.key_points.length > 0) {
    if (y > 250) { doc.addPage(); y = 20; }
    doc.setFontSize(13);
    doc.text("Key Points", 20, y);
    y += 8;
    doc.setFontSize(10);
    data.key_points.forEach((p) => {
      const lines = doc.splitTextToSize(`- ${p}`, 170);
      if (y + lines.length * 5 > 280) { doc.addPage(); y = 20; }
      doc.text(lines, 20, y);
      y += lines.length * 5 + 3;
    });
  }

  if (data.timestamps && data.timestamps.length > 0) {
    if (y > 250) { doc.addPage(); y = 20; }
    doc.setFontSize(13);
    doc.text("Timestamps", 20, y);
    y += 8;
    doc.setFontSize(10);
    data.timestamps.forEach((t) => {
      const lines = doc.splitTextToSize(t, 170);
      if (y + lines.length * 5 > 280) { doc.addPage(); y = 20; }
      doc.text(lines, 20, y);
      y += lines.length * 5 + 3;
    });
  }

  doc.save("youtube-summary.pdf");
}
