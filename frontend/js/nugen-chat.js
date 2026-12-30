(() => {
  const form = document.getElementById('aiChatForm');
  if (!form) return;

  const input = document.getElementById('aiChatInput');
  const send = document.getElementById('aiChatSend');
  const messages = document.getElementById('aiChatMessages');

  function addMessage(text, role) {
    const item = document.createElement('div');
    item.className = `ai-message ${role}`;
    item.textContent = text;
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
    return item;
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();

    const message = input.value.trim();
    if (!message) return;

    addMessage(message, 'user');
    input.value = '';
    input.disabled = true;
    send.disabled = true;
    send.textContent = 'Thinking…';

    const pending = addMessage('Checking your solar analysis…', 'assistant pending');

    let analysis = window.current || null;
    if (!analysis && typeof getToken === 'function' && getToken()) {
      try {
        const res = await apiFetch('/api/projects');
        if (res.projects && res.projects.length) {
          analysis = res.projects[0];
        }
      } catch {
        analysis = null;
      }
    }

    const context = analysis
      ? {
          hasAnalysis: true,
          projectName: analysis.name,
          location: analysis.location,
          roofAreaM2: analysis.roof,
          usableAreaM2: analysis.usable,
          systemSizeKwp: analysis.kwp,
          panelCount: analysis.panels,
          panelWattageW: 550,
          annualEnergyKwh: analysis.annual,
          annualSavingsInr: analysis.savings,
          installationCostInr: analysis.cost,
          paybackYears: analysis.payback,
          co2AvoidedKg: analysis.co2,
          solarResourceSource: analysis.solarStatus,
          liveSolarData: analysis.liveSolar,
          performanceRatio: 0.8,
          electricityRateInrPerKwh: 8,
          installationCostInrPerKwp: 55000,
          gridEmissionFactorKgPerKwh: 0.82,
        }
      : {
          hasAnalysis: false,
          location: document.getElementById('locInput')?.value || 'Not selected',
        };

    try {
      const data = await apiFetch('/api/chat', {
        method: 'POST',
        body: JSON.stringify({ message, context }),
      });

      pending.textContent = data.answer || 'I could not generate a response. Please try again.';
      pending.classList.remove('pending');
    } catch (error) {
      pending.textContent = `Sorry, I couldn't reach the AI service. ${error.message}`;
      pending.classList.add('error');
      pending.classList.remove('pending');
    } finally {
      input.disabled = false;
      send.disabled = false;
      send.textContent = 'Send';
      input.focus();
    }
  });
})();
