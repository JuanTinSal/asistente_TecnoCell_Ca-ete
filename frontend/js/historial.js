document.addEventListener('DOMContentLoaded', () => {
    const chat = document.getElementById('tc-chat');
    if (!chat) {
        return;
    }

    const form = document.getElementById('tc-chat-form');
    const input = document.getElementById('tc-chat-input');
    const messages = document.getElementById('tc-chat-messages');
    const status = document.getElementById('tc-chat-status');
    const submit = form.querySelector('button[type="submit"]');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
    const session = chat.dataset.sesion;

    function addMessage(text, kind) {
        const paragraph = document.createElement('p');
        paragraph.className = `tc-chat__bubble tc-chat__bubble--${kind}`;
        paragraph.textContent = text;
        messages.appendChild(paragraph);
        messages.scrollTop = messages.scrollHeight;
    }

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
        status.hidden = false;

        try {
            const response = await fetch('/chat.php', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRF-Token': csrfToken,
                },
                body: JSON.stringify({ sesion: session, mensaje: message }),
            });
            const result = await response.json();
            if (!response.ok) {
                throw new Error(typeof result.error === 'string' ? result.error : 'No se pudo enviar la pregunta.');
            }
            if (typeof result.respuesta !== 'string') {
                throw new Error('El asistente devolvió una respuesta no válida.');
            }
            addMessage(result.respuesta, 'assistant');
        } catch (error) {
            addMessage(
                error instanceof Error ? error.message : 'No se pudo contactar al asistente. Inténtalo nuevamente.',
                'error',
            );
        } finally {
            status.hidden = true;
            input.disabled = false;
            submit.disabled = false;
            input.focus();
        }
    });
});