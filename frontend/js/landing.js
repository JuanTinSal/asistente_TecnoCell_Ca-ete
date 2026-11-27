document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('bot-toggle');
    const panel = document.getElementById('bot-panel');
    const close = document.getElementById('bot-close');

    if (!toggle || !panel) {
        return;
    }

    function setPanelOpen(open) {
        panel.hidden = !open;
        toggle.setAttribute('aria-expanded', String(open));
        if (open) {
            document.getElementById('bot-input')?.focus();
        }
    }

    toggle.addEventListener('click', () => setPanelOpen(panel.hidden));
    close?.addEventListener('click', () => setPanelOpen(false));

    const form = document.getElementById('bot-form');
    if (!form) {
        return;
    }

    const input = document.getElementById('bot-input');
    const messages = document.getElementById('bot-messages');
    const loading = document.getElementById('bot-loading');
    const submit = form.querySelector('button[type="submit"]');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
    const endpoint = form.dataset.endpoint;

    function addMessage(text, kind) {
        const paragraph = document.createElement('p');
        paragraph.className = `bot-message bot-message--${kind}`;
        paragraph.textContent = text;
        messages.appendChild(paragraph);
        messages.scrollTop = messages.scrollHeight;
    }

    document.querySelectorAll('[data-prompt]').forEach((button) => {
        button.addEventListener('click', () => {
            input.value = button.dataset.prompt || '';
            input.focus();
        });
    });

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const message = input.value.trim();
        if (!message) {
            input.focus();
            return;
        }

        if (Array.from(message).length > 500) {
            addMessage('El mensaje no puede superar los 500 caracteres.', 'error');
            return;
        }

        addMessage(message, 'user');
        input.value = '';
        input.disabled = true;
        submit.disabled = true;
        loading.hidden = false;

        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': csrfToken || '',
                },
                body: JSON.stringify({
                    sesion: form.dataset.sesion,
                    mensaje: message,
                }),
            });
            const result = await response.json();
            if (!response.ok) {
                throw new Error(
                    typeof result.error === 'string'
                        ? result.error
                        : 'No se pudo enviar la consulta.',
                );
            }
            if (typeof result.respuesta !== 'string') {
                throw new Error('El asistente devolvió una respuesta no válida.');
            }
            addMessage(result.respuesta, 'assistant');
        } catch (error) {
            addMessage(
                error instanceof Error
                    ? error.message
                    : 'No se pudo contactar al asistente. Inténtalo nuevamente.',
                'error',
            );
        } finally {
            loading.hidden = true;
            input.disabled = false;
            submit.disabled = false;
            input.focus();
        }
    });
});
