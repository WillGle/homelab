(() => {
    const charts = document.querySelectorAll('main pre.mermaid');
    if (!charts.length) return;

    // Keep the theme selected by mdbook-mermaid and leave room for wrapped titles.
    mermaid.initialize({
        theme: mermaid.mermaidAPI.getConfig().theme,
        flowchart: {
            subGraphTitleMargin: { top: 8, bottom: 34 },
            nodeSpacing: 44,
            rankSpacing: 60,
        },
    });

    const viewer = document.createElement('dialog');
    viewer.className = 'diagram-viewer';
    viewer.setAttribute('aria-label', 'Expanded diagram');
    viewer.innerHTML = `
        <div class="diagram-tools">
            <button aria-label="Zoom out">−</button>
            <output></output>
            <button aria-label="Zoom in">+</button>
            <button>Fit</button>
            <button>Close</button>
        </div>
        <div class="diagram-stage"></div>`;
    document.body.append(viewer);
    const stage = viewer.querySelector('.diagram-stage');
    const [minus, plus, fit, close] = viewer.querySelectorAll('button');
    const level = viewer.querySelector('output');
    const pointers = new Map();
    let chart, placeholder, width, height, scale, x, y;

    function draw() {
        // Keep part of the drawing visible even after a long drag.
        const limitX = (stage.clientWidth + width * scale) / 2 - 40;
        const limitY = (stage.clientHeight + height * scale) / 2 - 40;
        x = Math.max(-limitX, Math.min(limitX, x));
        y = Math.max(-limitY, Math.min(limitY, y));
        chart.style.transform = `translate(${x}px, ${y}px) scale(${scale})`;
        level.value = Math.round(scale * 100) + '%';
    }

    function reset() {
        x = y = 0;
        scale = Math.min(1, (stage.clientWidth - 32) / width, (stage.clientHeight - 32) / height);
        draw();
    }

    function zoom(factor, cx = 0, cy = 0) {
        const next = Math.min(8, Math.max(Math.min(scale, 0.05), scale * factor));
        x = cx + (x - cx) * next / scale;
        y = cy + (y - cy) * next / scale;
        scale = next;
        draw();
    }

    function open(source) {
        const svg = source.querySelector('svg');
        if (!svg || viewer.hasAttribute("open")) return;
        chart = source;
        ({width, height} = svg.viewBox.baseVal);
        stage.style.setProperty("--chart-width", width + "px");
        stage.style.setProperty("--chart-height", height + "px");
        // Move the original to preserve SVG marker IDs and the reader's scroll position.
        placeholder = document.createElement('div');
        placeholder.style.height = chart.offsetHeight + 'px';
        chart.replaceWith(placeholder);
        stage.append(chart);
        viewer.showModal();
        reset();
    }

    for (const source of charts) {
        const expand = document.createElement('button');
        expand.className = 'diagram-expand';
        expand.textContent = '⤢  Expand diagram';
        expand.setAttribute('aria-haspopup', 'dialog');
        source.after(expand);
        expand.onclick = () => open(source);
        source.onclick = () => { if (!viewer.open) expand.click(); };
    }

    viewer.onclose = () => {
        pointers.clear();
        chart.style.removeProperty('transform');
        placeholder.replaceWith(chart);
    };
    plus.onclick = () => zoom(1.3);
    minus.onclick = () => zoom(1 / 1.3);
    fit.onclick = reset;
    close.onclick = () => viewer.close();
    window.addEventListener('resize', () => { if (viewer.open) reset(); });
    viewer.onkeydown = event => {
        event.stopPropagation(); // Disable mdBook chapter shortcuts while inspecting a graph.
        switch (event.key) {
            case '+': case '=': return plus.click();
            case '-': return minus.click();
            case '0': return reset();
            case 'ArrowLeft': x += 48; break;
            case 'ArrowRight': x -= 48; break;
            case 'ArrowUp': y += 48; break;
            case 'ArrowDown': y -= 48; break;
            default: return;
        }
        event.preventDefault();
        draw();
    };

    function zoomAt(factor, point) {
        const rect = stage.getBoundingClientRect();
        zoom(factor, point.clientX - rect.left - rect.width / 2,
            point.clientY - rect.top - rect.height / 2);
    }

    stage.onwheel = event => {
        event.preventDefault();
        zoomAt(event.deltaY < 0 ? 1.15 : 1 / 1.15, event);
    };
    stage.onpointerdown = event => {
        if (event.button !== 0) return;
        stage.setPointerCapture(event.pointerId);
        pointers.set(event.pointerId, event);
    };
    stage.onlostpointercapture = event => pointers.delete(event.pointerId);
    stage.onpointermove = event => {
        const previous = pointers.get(event.pointerId);
        if (!previous) return;
        pointers.set(event.pointerId, event);
        if (pointers.size === 1) {
            x += event.clientX - previous.clientX;
            y += event.clientY - previous.clientY;
            draw();
        } else if (pointers.size === 2) {
            const anchor = [...pointers.values()].find(p => p !== event);
            const distance = p => Math.hypot(p.clientX - anchor.clientX, p.clientY - anchor.clientY);
            if (distance(previous) > 0) zoomAt(distance(event) / distance(previous), anchor);
        }
    };
})();
