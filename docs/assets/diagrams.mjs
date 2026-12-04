const mermaid = window.mermaid;

mermaid.initialize({
  startOnLoad: false,
  securityLevel: "strict",
  theme: "base",
  themeVariables: {
    fontFamily: '"Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif',
    primaryColor: "#e7f4f1",
    primaryTextColor: "#142e3a",
    primaryBorderColor: "#6ea49d",
    secondaryColor: "#ebf2f7",
    tertiaryColor: "#f8fbfc",
    lineColor: "#4e737c",
  },
  flowchart: { htmlLabels: false },
});

await document.fonts.ready;
for (const [index, source] of [...document.querySelectorAll(".guide-diagram-source")].entries()) {
  const figure = document.createElement("div");
  figure.className = "mermaid";
  try {
    const { svg } = await mermaid.render(`mermaid-${index}`, source.textContent.trim());
    figure.innerHTML = svg;
    const diagram = figure.querySelector("svg");
    if (diagram.viewBox.baseVal.width > 650) diagram.dataset.wide = "";
    source.replaceWith(figure);
  } catch (error) {
    source.className = "mermaid diagram-error";
    console.error("Mermaid diagram could not render", error);
  }
}
document.documentElement.dataset.diagramsReady = "true";
