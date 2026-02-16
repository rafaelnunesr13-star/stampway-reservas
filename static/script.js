document.addEventListener('DOMContentLoaded', function () {

    const calendarEl = document.getElementById('calendar');
    let salaFiltroAtual = ''; // Começa VAZIO = nenhuma reserva

    const calendar = new FullCalendar.Calendar(calendarEl, {
        initialView: 'dayGridMonth',
        locale: 'pt-br',
        buttonText: { 
            today: 'hoje',
            month: 'mês',
            week: 'semana',
            day: 'dia'
        },
        headerToolbar: {
            left: 'prev,next today',
            center: 'title',
            right: 'dayGridMonth,timeGridWeek,timeGridDay' // VISUALIZAÇÃO SEMANA/DIA
        },
        height: 'auto',
        slotMinTime: '07:00:00',   // Começa 7h
        slotMaxTime: '20:00:00',    // Termina 20h
        allDaySlot: false,

        events: function(fetchInfo, successCallback, failureCallback) {
            let url = "/eventos";
            if (salaFiltroAtual && salaFiltroAtual !== "") {
                url += "?sala=" + encodeURIComponent(salaFiltroAtual);
                fetch(url)
                    .then(response => response.json())
                    .then(data => successCallback(data))
                    .catch(error => failureCallback(error));
            } else {
                // NENHUMA SALA SELECIONADA = calendário limpo
                successCallback([]);
            }
        },

        eventClick: function(info) {
            const evento = info.event;
            const emailDono = evento.extendedProps.email;
            const usuarioLogado = USUARIO_EMAIL;

            document.getElementById("modalTitulo").innerHTML = 
                `<b>${evento.title}</b>`;

            document.getElementById("modalSala").textContent = evento.extendedProps.sala;
            document.getElementById("modalData").textContent = evento.extendedProps.data;
            document.getElementById("modalHorario").textContent = 
                `${evento.extendedProps.hora_inicio} às ${evento.extendedProps.hora_fim}`;
            document.getElementById("modalEmail").textContent = evento.extendedProps.email;
            document.getElementById("modalAssunto").textContent = evento.title;

            // MOSTRA/ESCONDE botões baseado no dono
            const btnEditar = document.getElementById("btnEditar");
            const btnCancelar = document.getElementById("btnCancelar");
            const donoReserva = document.getElementById("donoReserva");

            if (emailDono === usuarioLogado) {
                btnEditar.style.display = "inline-block";
                btnCancelar.style.display = "inline-block";
                donoReserva.style.display = "block";
            } else {
                btnEditar.style.display = "none";
                btnCancelar.style.display = "none";
                donoReserva.style.display = "none";
            }

            // BOTÃO CANCELAR
            document.getElementById("btnCancelar").onclick = async () => {
                if (!confirm("Tem certeza que deseja cancelar esta reserva?")) return;

                const formData = new FormData();
                formData.append("id", evento.id);

                const resposta = await fetch("/cancelar", {
                    method: "POST",
                    body: formData
                });

                const resultado = await resposta.json();

                if (resultado.status === "ok") {
                    alert(resultado.mensagem);
                    calendar.refetchEvents();
                    bootstrap.Modal.getInstance(document.getElementById("modalEvento")).hide();
                } else {
                    alert(resultado.mensagem);
                }
            };

            // BOTÃO EDITAR
            document.getElementById("btnEditar").onclick = () => {
                document.getElementById("editId").value = evento.id;
                document.getElementById("editSala").value = evento.extendedProps.sala;
                document.getElementById("editData").value = evento.extendedProps.data;
                document.getElementById("editInicio").value = evento.extendedProps.hora_inicio;
                document.getElementById("editFim").value = evento.extendedProps.hora_fim;
                document.getElementById("editAssunto").value = evento.title;

                bootstrap.Modal.getInstance(document.getElementById("modalEvento")).hide();
                new bootstrap.Modal(document.getElementById("modalEditar")).show();
            };

            // BOTÃO EMAIL (CONVITE DE AGENDAMENTO)
            document.getElementById("btnEmail").onclick = () => {
                const sala = evento.extendedProps.sala;
                const data = evento.extendedProps.data;
                const inicio = evento.extendedProps.hora_inicio;
                const fim = evento.extendedProps.hora_fim;
                const assunto = evento.title;
                
                // Formata data para dd/mm/aaaa
                const dataFormatada = data.split('-').reverse().join('/');
                
                // CRIA LINK DO OUTLOOK AGENDAMENTO
                // Formato: start=YYYYMMDDTHHMMSS&end=YYYYMMDDTHHMMSS
                const dataInicio = data.replace(/-/g, '') + 'T' + inicio.replace(':', '') + '00';
                const dataFim = data.replace(/-/g, '') + 'T' + fim.replace(':', '') + '00';
                
                const outlookUrl = `https://outlook.office.com/calendar/0/deeplink/compose?subject=${encodeURIComponent(assunto)}&body=${encodeURIComponent(`Sala: ${sala}\nLocal: Stampway\nReservado por: ${evento.extendedProps.email}`)}&location=${encodeURIComponent(sala)}&startdt=${dataInicio}&enddt=${dataFim}`;
                
                // Tenta abrir app do Outlook, se não, abre web
                window.location.href = outlookUrl;
                
                // Fallback para mailto tradicional
                setTimeout(() => {
                    const mailtoLink = `mailto:?subject=${encodeURIComponent(`Convite: ${assunto} - ${sala}`)}&body=${encodeURIComponent(
                        `Você está convidado para uma reunião!\n\n` +
                        `📍 Local: ${sala} - Stampway\n` +
                        `📅 Data: ${dataFormatada}\n` +
                        `⏰ Horário: ${inicio} às ${fim}\n` +
                        `📌 Assunto: ${assunto}\n` +
                        `👤 Solicitante: ${evento.extendedProps.email}\n\n` +
                        `---\n` +
                        `Sistema de Reservas Stampway`
                    )}`;
                    window.open(mailtoLink, '_blank');
                }, 100);
            };

            new bootstrap.Modal(document.getElementById("modalEvento")).show();
        },

        dateClick: function(info) {
            document.querySelectorAll('.fc-daygrid-day').forEach(d => {
                d.classList.remove('dia-selecionado');
            });
            info.dayEl.classList.add('dia-selecionado');
            document.getElementById("inputData").value = info.dateStr;
        }
    });

    calendar.render();

    // ===========================================
    // FILTRO - OPÇÃO "NENHUMA" É O PADRÃO
    // ===========================================
    
    // Inicializa com "Nenhuma" selecionado
    document.getElementById("filtroSala").value = "";
    salaFiltroAtual = "";
    calendar.refetchEvents();

    // Evento do botão filtrar
    document.getElementById("btnFiltrar").addEventListener("click", function() {
        salaFiltroAtual = document.getElementById("filtroSala").value;
        calendar.refetchEvents();
    });

    // ===========================================
    // FORMULÁRIO DE RESERVA
    // ===========================================
    
    // Data mínima = hoje
    const hoje = new Date().toISOString().split('T')[0];
    document.getElementById("inputData").min = hoje;
    document.getElementById("editData").min = hoje;

    document.getElementById("formReserva").addEventListener("submit", async function(e) {
        e.preventDefault();

        const formData = new FormData(this);

        const resposta = await fetch("/reservar", {
            method: "POST",
            body: formData
        });

        const resultado = await resposta.json();

        if (resultado.status === "ok") {
            alert("✅ " + resultado.mensagem);
            calendar.refetchEvents();
            this.reset();
            document.getElementById("inputData").min = hoje;
        } else {
            alert("❌ " + resultado.mensagem);
        }
    });

    // ===========================================
    // EDIÇÃO DE RESERVA
    // ===========================================
    
    document.getElementById("btnSalvarEdicao").onclick = async () => {
        const formData = new FormData();
        formData.append("id", document.getElementById("editId").value);
        formData.append("sala", document.getElementById("editSala").value);
        formData.append("data", document.getElementById("editData").value);
        formData.append("hora_inicio", document.getElementById("editInicio").value);
        formData.append("hora_fim", document.getElementById("editFim").value);
        formData.append("assunto", document.getElementById("editAssunto").value);

        const resposta = await fetch("/editar", {
            method: "POST",
            body: formData
        });

        const resultado = await resposta.json();

        if (resultado.status === "ok") {
            alert("✅ " + resultado.mensagem);
            calendar.refetchEvents();
            bootstrap.Modal.getInstance(document.getElementById("modalEditar")).hide();
        } else {
            alert("❌ " + resultado.mensagem);
        }
    };

});