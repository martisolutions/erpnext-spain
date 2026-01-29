
$(document).on('app_ready', function() {
    // Only initialized once
    if ($('#ms-chat-widget-root').length > 0) return;
    console.log('MS AI Chat Widget Loaded - v1.0.2');

    const STORE_KEY = 'ms_ai_chat_history_' + frappe.boot.user.name;
    
    // Setup UI
    const widgetHtml = `
    <div id="ms-chat-widget-root">
        <style>
            #ms-chat-icon {
                position: fixed;
                bottom: 20px;
                right: 20px;
                width: 60px;
                height: 60px;
                background-color: #0b66ff;
                border-radius: 50%;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: grab;
                z-index: 10001;
                transition: transform 0.2s;
                color: white;
            }
            #ms-chat-icon:active { cursor: grabbing; }
            #ms-chat-icon:hover { transform: scale(1.05); }
            
            #ms-chat-window {
                position: fixed;
                bottom: 90px;
                right: 20px;
                width: 350px;
                height: 500px;
                max-height: 80vh;
                background: white;
                border: 1px solid #ddd;
                border-radius: 12px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.2);
                display: none;
                flex-direction: column;
                z-index: 10001;
                overflow: hidden;
            }
            
            .ms-chat-header {
                padding: 12px 16px;
                background: #fcfcfc;
                border-bottom: 1px solid #eee;
                font-weight: 600;
                display: flex;
                justify-content: space-between;
                align-items: center;
                user-select: none;
            }
            
            .ms-chat-body {
                flex: 1;
                overflow-y: auto;
                padding: 12px;
                display: flex;
                flex-direction: column;
                gap: 8px;
                background: #fff;
            }
            
            .ms-chat-footer {
                padding: 12px;
                border-top: 1px solid #eee;
                background: #fcfcfc;
            }
            
            .ms-input-group {
                display: flex;
                gap: 8px;
                align-items: center;
            }
            
            #ms-chat-input {
                flex: 1;
                border: 1px solid #ddd;
                border-radius: 20px;
                padding: 8px 12px;
                outline: none;
                font-size: 13px;
                background: #fff;
            }
            #ms-chat-input:focus { border-color: #0b66ff; }

            .ms-add-btn {
                background: #f0f0f0;
                color: #555;
                border: 1px solid #ddd;
                border-radius: 50%;
                width: 32px;
                height: 32px;
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
                font-size: 20px;
                font-weight: bold;
                transition: background 0.2s;
                flex-shrink: 0;
            }
            .ms-add-btn:hover { background: #e0e0e0; }

            #ms-staged-badge {
                position: absolute;
                top: -8px;
                right: -8px;
                background: #0b66ff;
                color: white;
                border-radius: 50%;
                width: 18px;
                height: 18px;
                font-size: 11px;
                display: none;
                align-items: center;
                justify-content: center;
                border: 2px solid white;
                font-weight: bold;
                pointer-events: none;
            }

            .ms-dropdown {
                position: absolute;
                bottom: 45px;
                left: 0;
                background: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                display: none;
                flex-direction: column;
                z-index: 10002;
                min-width: 160px;
            }
            .ms-dropdown-item {
                padding: 10px 15px;
                cursor: pointer;
                font-size: 14px;
                color: #333;
                display: flex;
                align-items: center;
                gap: 8px;
            }
            .ms-dropdown-item:hover { background: #f5f5f5; }
            .ms-dropdown-item:first-child { border-radius: 8px 8px 0 0; }
            .ms-dropdown-item:last-child { border-radius: 0 0 8px 8px; }
            
            /* Messages */
            .ms-msg { max-width: 85%; padding: 8px 12px; border-radius: 12px; font-size: 14px; line-height: 1.4; word-wrap: break-word; }
            .ms-msg.user { align-self: flex-end; background-color: #0b66ff; color: #fff; border-bottom-right-radius: 2px; }
            .ms-msg.ai { align-self: flex-start; background-color: #f0f0f0; color: #111; border-bottom-left-radius: 2px; }
            .ms-msg.ai p { margin: 0 0 5px 0; }
            .ms-msg.ai pre { background: #e0e0e0; padding: 6px; border-radius: 4px; overflow-x: auto; }
            
            .ms-send-btn {
                background: #0b66ff;
                color: white;
                border: none;
                border-radius: 50%;
                width: 32px;
                height: 32px;
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
            }
            .ms-send-btn svg { width: 16px; height: 16px; }
        </style>

        <div id="ms-chat-icon" title="AI Chat">
            <svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
        </div>

        <div id="ms-chat-window">
            <div class="ms-chat-header">
                <span>AI Assistant</span>
                <span class="close-chat" style="cursor:pointer; font-size: 18px;">&times;</span>
            </div>
            <div class="ms-chat-body" id="ms-chat-messages">
                <div style="text-align:center; color:#999; font-size:12px; margin-top:20px;">Start a conversation...</div>
            </div>
            <div class="ms-chat-footer">
                <div class="ms-input-group" style="position: relative;">
                    <div style="position: relative; display: flex;">
                        <button class="ms-add-btn" id="ms-add-btn" type="button">+</button>
                        <div id="ms-staged-badge">0</div>
                    </div>
                    <div class="ms-dropdown" id="ms-chat-dropdown">
                        <div class="ms-dropdown-item" id="ms-upload-doc">
                            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
                            <span>Subir Documento</span>
                        </div>
                    </div>
                    <input type="file" id="ms-file-input" style="display:none;" accept="application/pdf,image/*">
                    <input type="text" id="ms-chat-input" placeholder="Escribe un mensaje..." autocomplete="off">
                    <button class="ms-send-btn" id="ms-send-btn">
                         <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
                    </button>
                </div>
                <div style="font-size:11px; color:#888; margin-top:6px; display:flex; align-items:center;">
                     <label style="cursor:pointer; display:flex; align-items:center; gap:4px;">
                        <input type="checkbox" id="ms-test-mode"> Test Mode
                     </label>
                     <span style="flex:1"></span>
                     <span style="cursor:pointer; color:#red;" id="ms-clear-chat">Clear</span>
                </div>
            </div>
        </div>
    </div>
    `;

    $('body').append(widgetHtml);

    const $icon = $('#ms-chat-icon');
    const $window = $('#ms-chat-window');
    const $messages = $('#ms-chat-messages');
    const $input = $('#ms-chat-input');
    const $sendBtn = $('#ms-send-btn');
    const $close = $('.close-chat');
    const $clear = $('#ms-clear-chat');
    const $addBtn = $('#ms-add-btn');
    const $dropdown = $('#ms-chat-dropdown');
    const $fileInput = $('#ms-file-input');
    const $uploadDoc = $('#ms-upload-doc');
    const $stagedBadge = $('#ms-staged-badge');

    // Toggle Chat
    $icon.on('click', (e) => {
        if ($icon.data('is-dragging')) return;
        $window.toggle();
        if($window.is(':visible')) {
             $window.css({ display: 'flex' });
             scrollToBottom();
             $input.focus();
        }
    });

    $close.on('click', () => $window.hide());

    $clear.on('click', () => {
        messageHistory = [];
        stagedFiles = [];
        updateStagedUI();
        saveToStorage();
        $messages.empty();
    });

    // Dropdown and File handling
    let stagedFiles = [];

    function updateStagedUI() {
        const count = stagedFiles.length;
        if (count > 0) {
            $stagedBadge.text(count).css('display', 'flex');
        } else {
            $stagedBadge.hide();
        }
    }

    $addBtn.on('click', (e) => {
        e.stopPropagation();
        $dropdown.toggle();
    });

    $(document).on('click', (e) => {
        if (!$addBtn.is(e.target) && $addBtn.has(e.target).length === 0 && 
            !$dropdown.is(e.target) && $dropdown.has(e.target).length === 0) {
            $dropdown.hide();
        }
    });

    $uploadDoc.on('click', () => {
        $dropdown.hide();
        $fileInput.click();
    });

    $fileInput.on('change', function() {
        const file = this.files[0];
        if (!file) return;
        console.log('File selected:', file.name);

        const reader = new FileReader();
        reader.onload = function(e) {
            console.log('File loaded into memory:', file.name);
            stagedFiles.push({
                name: file.name,
                data: e.target.result,
                type: file.type
            });
            updateStagedUI();
        };
        reader.readAsDataURL(file);
        
        // Reset input
        this.value = '';
    });

    // Drag Logic for Icon
    let isDragging = false;
    let hasMoved = false;
    let offset = { x: 0, y: 0 };
    let startPos = { x:0, y:0 };

    $icon.on('mousedown', function(e) {
        isDragging = true;
        hasMoved = false;
        startPos = { x: e.clientX, y: e.clientY };
        
        const rect = this.getBoundingClientRect();
        // Calculate offset from the bottom-right corner of the window to maintain valid CSS positioning
        // Actually, let's stick to using fixed left/top or right/bottom.
        // Let's use left/top for dragging.
        
        offset.x = e.clientX - rect.left;
        offset.y = e.clientY - rect.top;
        
        $(this).css({
             transition: 'none',
             right: 'auto',
             bottom: 'auto',
             left: rect.left,
             top: rect.top
        });
    });

    $(document).on('mousemove', function(e) {
        if (!isDragging) return;
        
        const dx = e.clientX - startPos.x;
        const dy = e.clientY - startPos.y;
        if (Math.abs(dx) > 3 || Math.abs(dy) > 3) {
            hasMoved = true;
            $icon.data('is-dragging', true);
        }

        const x = e.clientX - offset.x; 
        const y = e.clientY - offset.y;
        
        // Keep within viewport
        const maxW = $(window).width() - $icon.outerWidth();
        const maxH = $(window).height() - $icon.outerHeight();

        $icon.css({
            left: Math.min(Math.max(0, x), maxW),
            top: Math.min(Math.max(0, y), maxH)
        });
    });

    $(document).on('mouseup', function() {
        if(isDragging) {
             isDragging = false;
             $icon.css('transition', 'transform 0.2s');
             setTimeout(() => {
                 $icon.data('is-dragging', false);
             }, 50);
        }
    });

    
    // Core Logic
    
    // State
    let messageHistory = [];
    try {
        messageHistory = JSON.parse(localStorage.getItem(STORE_KEY)) || [];
        if (messageHistory.length > 0) {
            $messages.empty(); // remove default msg
            messageHistory.forEach(m => appendUI(m.role, m.text));
        }
    } catch(e) {}


    function appendUI(role, text) {
        if ($messages.find('.ms-msg').length === 0) $messages.empty(); 

        const $el = $('<div>').addClass('ms-msg ' + role);
        if(role === 'ai') {
            try {
                $el.html(frappe.markdown(text));
            } catch(e) {
                 $el.text(text);
            }
        } else {
            $el.text(text);
        }
        $messages.append($el);
    }

    function scrollToBottom() {
        $messages.scrollTop($messages[0].scrollHeight);
    }

    function append(role, text, save=true) {
        appendUI(role, text);
        scrollToBottom();
        
        if(save) {
            messageHistory.push({ role, text });
            saveToStorage();
        }
    }

    function saveToStorage() {
        localStorage.setItem(STORE_KEY, JSON.stringify(messageHistory));
    }

    function sendMessage(textOverride = null) {
        const txt = textOverride !== null ? textOverride : $input.val().trim();
        const hasFiles = stagedFiles.length > 0;
        
        if(!txt && !hasFiles) return;

        let displayMsg = txt;
        if (hasFiles) {
            const fileNames = stagedFiles.map(f => f.name).join(', ');
            displayMsg = (txt ? txt + "\n" : "") + "[Archivos: " + fileNames + "]";
        }

        append('user', displayMsg);
        if (textOverride === null) $input.val('');

        const use_test = $('#ms-test-mode').prop('checked') ? '1' : '0';
        
        // Show loading and set a 60s timeout for workflow completion
        const $loading = $('<div>').addClass('ms-msg ai loading-msg').text('Pensando...');
        $messages.append($loading);
        scrollToBottom();

        // Copy files to local variable and clear queue
        const filesToSend = [...stagedFiles];
        stagedFiles = [];
        updateStagedUI();

        let timedOut = false;
        const timeoutId = setTimeout(function() {
            timedOut = true;
            $('.loading-msg').remove();
            append('ai', 'Sin respuesta válida');
        }, 60000); // 60 seconds

        const callArgs = {
            message: txt || (filesToSend.length > 0 ? "Archivos adjuntos: " + filesToSend.length : ""),
            use_test: use_test
        };

        if (filesToSend.length > 0) {
            // Send as JSON string to avoid depth issues if any, or just pass as array
            callArgs.attachments = JSON.stringify(filesToSend);
        }

        frappe.call({
            method: 'martisolutions.martisolutions.api.send_message',
            type: filesToSend.length > 0 ? 'POST' : 'GET',
            args: callArgs,
            callback: function(r) {
                clearTimeout(timeoutId);
                if (timedOut) return; 
                $('.loading-msg').remove();

                let text = '';
                if (r && r.message) {
                    const msg = r.message;
                    if (msg.status === 'ok') {
                        let resp = msg.response ?? msg.raw ?? msg;
                        if (typeof resp === 'object') {
                            resp = resp.reply || resp.response || resp.message || resp.text || JSON.stringify(resp);
                        }
                        text = resp || 'Procesando...';
                    } else if (msg.formatted) {
                         text = msg.formatted;
                    } else if (msg.raw) {
                        text = (typeof msg.raw === 'object') ? (msg.raw.reply || JSON.stringify(msg.raw)) : msg.raw;
                    } else if (msg.status === 'processing' || msg.status === 'in_progress') {
                        text = 'Procesando...';
                    } else {
                        text = (typeof msg === 'object') ? (msg.response || msg.raw || JSON.stringify(msg)) : String(msg);
                    }
                } else {
                    text = 'Procesando...';
                }

                append('ai', text);
            },
            error: function(r) {
                clearTimeout(timeoutId);
                if (timedOut) return;
                $('.loading-msg').remove();
                
                // If 403/1010, give a more helpful message
                let errorMsg = JSON.stringify(r);
                if (errorMsg.includes('1010')) {
                    append('ai', 'Error 403 (1010): La subida de archivos grandes puede estar bloqueada por el firewall. Intenta con un archivo más pequeño o contacta con soporte.');
                } else {
                    append('ai', 'Error: ' + errorMsg);
                }
            }
        });
    }

    $sendBtn.on('click', () => sendMessage());
    $input.on('keypress', function(e) {
        if(e.which === 13) sendMessage();
    });

});
