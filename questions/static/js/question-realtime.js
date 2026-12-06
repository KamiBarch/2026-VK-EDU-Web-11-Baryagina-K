document.addEventListener("DOMContentLoaded", () => {
    const configEl = document.getElementById("realtime-config");
    if (!configEl) {
        console.warn("realtime: блок #realtime-config не найден");
        return;
    }
    if (typeof Centrifuge === "undefined") {
        console.error("realtime: библиотека Centrifuge не загружена");
        return;
    }

    const wsUrl = configEl.dataset.wsUrl;
    const channelName = configEl.dataset.channel;
    const tokenUrl = configEl.dataset.tokenUrl;
    const cardUrlTemplate = configEl.dataset.cardUrlTemplate;
    const isFirstPage = configEl.dataset.isFirstPage === "true";
    const containerId = configEl.dataset.answersContainerId || "answers-list";
    const emptyMsgId = configEl.dataset.emptyMsgId || "no-answers-msg";
    const countId = configEl.dataset.countId || "answers-count";

    console.log("realtime: старт", { wsUrl, channelName, tokenUrl, isFirstPage });

    // connection-токен: Django выдаёт его на /centrifugo/token/
    async function fetchToken() {
        const response = await fetch(tokenUrl, { credentials: "same-origin" });
        if (!response.ok) {
            throw new Error(`Failed to fetch token: ${response.status}`);
        }
        const data = await response.json();
        return data.token;
    }

    async function fetchCardElement(answerId) {
        if (!cardUrlTemplate) {
            return null;
        }
        try {
            const response = await fetch(
                cardUrlTemplate.replace("/0/", `/${answerId}/`),
                { credentials: "same-origin", headers: { Accept: "text/html" } }
            );
            if (!response.ok) {
                return null;
            }
            const holder = document.createElement("template");
            holder.innerHTML = (await response.text()).trim();
            return holder.content.firstElementChild;
        } catch (error) {
            console.warn("realtime: не удалось получить карточку", error);
            return null;
        }
    }

    // карточка если сервер не отдал HTML( нет лайка и апрув галочки)
    function buildAnswerCard(payload) {
        const card = document.createElement("article");
        card.id = `answer-${payload.answer_id}`;
        card.className = "card mb-3 shadow-sm border-0";

        const cardBody = document.createElement("div");
        cardBody.className = "card-body d-flex gap-3";

        const side = document.createElement("div");
        side.className =
            "flex-shrink-0 text-center d-flex flex-column align-items-center gap-1";

        const avatar = document.createElement("img");
        avatar.className = "rounded avatar";
        avatar.width = 64;
        avatar.height = 64;
        avatar.alt = "Аватар автора";
        avatar.src = payload.author_avatar || "";

        const author = document.createElement("span");
        author.className = "fw-bold small";
        author.textContent = payload.author || "Anonymous";

        side.append(avatar, author);

        const content = document.createElement("div");
        content.className = "flex-grow-1 question-body";

        const time = document.createElement("time");
        time.className = "text-muted";
        time.dateTime = payload.created_at || "";
        time.textContent = "0 minutes ago";

        const text = document.createElement("p");
        text.className = "text-break mb-3";
        text.textContent = payload.text || "";

        content.append(time, text);
        cardBody.append(side, content);
        card.appendChild(cardBody);
        return card;
    }

    function incrementCounter() {
        const countEl = document.getElementById(countId);
        if (!countEl) {
            return;
        }
        const match = countEl.textContent.match(/(\d+)/);
        if (match) {
            countEl.textContent = `Answers: ${Number(match[1]) + 1}`;
        }
    }

    async function onNewAnswer(payload) {
        console.log("realtime: новый ответ", payload);
        const cardId = `answer-${payload.answer_id}`;

        // ответ уже есть
        if (payload.answer_id && document.getElementById(cardId)) {
            return;
        }

        incrementCounter();

        if (!isFirstPage) {
            alert("Появился новый ответ на этот вопрос.");
            return;
        }

        const card = (await fetchCardElement(payload.answer_id)) || buildAnswerCard(payload);

        // пока ждали ответ карточка могла почвиться
        if (document.getElementById(cardId)) {
            return;
        }

        // первый ответ
        let listEl = document.getElementById(containerId);
        if (!listEl) {
            const emptyMsg = document.getElementById(emptyMsgId);
            if (emptyMsg) {
                emptyMsg.remove();
            }
            listEl = document.createElement("div");
            listEl.id = containerId;
            configEl.insertAdjacentElement("beforebegin", listEl);
        }

        listEl.appendChild(card);
    }

    const centrifuge = new Centrifuge(wsUrl, {
        getToken: fetchToken,
    });

    const subscription = centrifuge.newSubscription(channelName);

    centrifuge.on("connecting", (ctx) => console.log("realtime: connecting", ctx));
    centrifuge.on("connected", (ctx) => console.log("realtime: connected", ctx));
    centrifuge.on("disconnected", (ctx) => console.log("realtime: disconnected", ctx));
    centrifuge.on("error", (ctx) => console.error("realtime: error", ctx));

    subscription.on("subscribing", (ctx) => console.log("realtime: subscribing", ctx));
    subscription.on("subscribed", (ctx) => console.log("realtime: subscribed", channelName, ctx));
    subscription.on("error", (ctx) => console.error("realtime: subscription error", ctx));
    subscription.on("publication", (ctx) => {
        onNewAnswer(ctx.data || {});
    });

    subscription.subscribe();
    centrifuge.connect();
});