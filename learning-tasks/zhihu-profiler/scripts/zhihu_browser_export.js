/**
 * 知乎答主历史回答轻量导出脚本（在已登录的浏览器 Console 中运行）
 *
 * 使用方法：
 * 1. 打开目标答主的知乎主页：https://www.zhihu.com/people/<url_token>/answers
 * 2. 按 F12 打开开发者工具 -> Console
 * 3. 粘贴本脚本全部内容并回车运行
 * 4. 等待拉取完成，浏览器会自动下载 <url_token>_answers.json
 *
 * 注意：脚本采用低频串行请求（默认每页间隔 1.8 秒），仅读取公开分页接口。
 */
(async function exportZhihuAnswers() {
  const match = window.location.pathname.match(/\/people\/([^/]+)/);
  if (!match) {
    console.error("❌ 请先打开知乎答主个人主页（URL 中需包含 /people/<url_token>）");
    return;
  }

  const urlToken = match[1];
  const limit = 20;
  const baseDelayMs = 1800; // 低频防风控间隔
  let offset = 0;
  let isEnd = false;
  const allAnswers = [];

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  console.log(`🚀 开始导出答主 [${urlToken}] 的历史回答...`);

  while (!isEnd) {
    const includeFields =
      "data[*].is_normal,voteup_count,comment_count,created_time,updated_time,content,question.title,question.id";
    const apiUrl = `https://www.zhihu.com/api/v4/members/${encodeURIComponent(
      urlToken
    )}/answers?include=${encodeURIComponent(includeFields)}&offset=${offset}&limit=${limit}&sort_by=created`;

    try {
      const resp = await fetch(apiUrl, { credentials: "include" });
      if (!resp.ok) {
        console.error(`❌ 请求失败 HTTP ${resp.status}（offset=${offset}），已停止。`);
        break;
      }

      const json = await resp.json();
      const items = Array.isArray(json.data) ? json.data : [];

      for (const item of items) {
        allAnswers.push({
          id: item.id,
          question_id: item.question?.id ?? null,
          question_title: item.question?.title ?? "（无标题）",
          created_time: item.created_time ?? 0,
          updated_time: item.updated_time ?? 0,
          voteup_count: item.voteup_count ?? 0,
          comment_count: item.comment_count ?? 0,
          content_html: item.content ?? "",
          url: `https://www.zhihu.com/question/${item.question?.id ?? ""}/answer/${item.id ?? ""}`,
        });
      }

      console.log(`📦 已拉取 ${allAnswers.length} 篇回答...`);

      isEnd = Boolean(json.paging?.is_end) || items.length === 0;
      offset += limit;

      if (!isEnd) {
        const jitter = Math.floor(Math.random() * 500);
        await sleep(baseDelayMs + jitter);
      }
    } catch (err) {
      console.error("❌ 拉取异常：", err);
      break;
    }
  }

  if (allAnswers.length === 0) {
    console.warn("⚠️ 未拉取到任何回答，请检查是否已登录或该答主无公开回答。");
    return;
  }

  const payload = {
    url_token: urlToken,
    exported_at: new Date().toISOString(),
    total: allAnswers.length,
    answers: allAnswers,
  };

  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: "application/json;charset=utf-8",
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${urlToken}_answers.json`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(a.href);

  console.log(`✅ 导出完成！共 ${allAnswers.length} 篇回答，已保存为 ${urlToken}_answers.json`);
})();
