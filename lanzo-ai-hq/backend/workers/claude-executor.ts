/**
 * Production executor: runs one AI employee on one task with the Claude Messages API (manual
 * tool loop, self-hosted in our worker so every call passes our budget and permission checks).
 *
 * Per API call: count tokens → reserve (input estimate + max_tokens of output at list price)
 * → call → settle with the real `usage`. Tools are strict JSON schemas, `tool_choice: auto`
 * (forced tool choice is rejected by the current Opus/Sonnet models). Opus/Sonnet requests opt
 * into server-side refusal fallbacks; the model that actually served is the one we price.
 *
 * NOT EXECUTED IN PHASE 1/2-PREP: nothing constructs this unless the gate in ./gate.ts is open.
 */
import Anthropic from "@anthropic-ai/sdk";
import { MODELS, pickModel } from "@/lib/claude/models";
import type { AgentExecutor, ExecutionRequest, ExecutionResult, RunContext, StepUsage } from "./engine";

const MAX_TOKENS = 8000;
const MAX_ITERATIONS = 8;
const WEB_SEARCH_USD = 0.01; // $10 per 1,000 searches
const WEB_SEARCH_MAX_USES = 3;
/** Price used when the serving model is not in our table (e.g. a fallback): deliberately high. */
const UNKNOWN_PRICE = { input: 10, output: 50, cacheRead: 1 };

function price(model: string) {
  return Object.values(MODELS).find((m) => model.startsWith(m.id)) ?? UNKNOWN_PRICE;
}

export function costOf(model: string, u: { input_tokens: number; output_tokens: number; cache_read_input_tokens?: number | null; cache_creation_input_tokens?: number | null; server_tool_use?: { web_search_requests?: number } | null }) {
  const p = price(model);
  const usd =
    (u.input_tokens * p.input + (u.cache_creation_input_tokens ?? 0) * p.input * 1.25 + (u.cache_read_input_tokens ?? 0) * p.cacheRead + u.output_tokens * p.output) / 1_000_000 +
    (u.server_tool_use?.web_search_requests ?? 0) * WEB_SEARCH_USD;
  return Math.round(usd * 1e6) / 1e6;
}

export class ClaudeExecutor implements AgentExecutor {
  constructor(private client: Anthropic = new Anthropic()) {}

  async run(req: ExecutionRequest, ctx: RunContext): Promise<ExecutionResult> {
    const model = pickModel(req.agent.model_tier, "standard");
    const tools: Anthropic.Beta.Messages.BetaToolUnion[] = req.tools.map((t) => ({ name: t.name, description: t.description, strict: true, input_schema: t.input_schema as Anthropic.Beta.Messages.BetaTool.InputSchema }));
    const research = req.agent.role === "researcher";
    if (research) tools.push({ type: "web_search_20260318", name: "web_search", max_uses: WEB_SEARCH_MAX_USES });
    const messages: Anthropic.Beta.Messages.BetaMessageParam[] = [{ role: "user", content: req.prompt }];
    const withFallback = model.id !== MODELS.fast.id; // Haiku has no server-side fallback
    let spent = 0;
    let lastText = "";

    for (let i = 0; i < MAX_ITERATIONS; i++) {
      if (!(await ctx.shouldContinue())) return { final_text: lastText, stopped: "handed_off" };

      const counted = await this.client.messages.countTokens({ model: model.id, system: req.system, messages: messages as Anthropic.MessageParam[], tools: req.tools.map((t) => ({ name: t.name, description: t.description, input_schema: t.input_schema as Anthropic.Tool.InputSchema })) });
      const estimate = (counted.input_tokens * model.input + MAX_TOKENS * model.output) / 1_000_000 + (research ? WEB_SEARCH_MAX_USES * WEB_SEARCH_USD : 0);
      if (spent + estimate > req.maxRunUsd) return { final_text: lastText, stopped: "budget" };
      const hold = await ctx.reserve(estimate);
      if (!hold.ok) return { final_text: lastText, stopped: "budget" };

      let response: Anthropic.Beta.Messages.BetaMessage;
      try {
        response = await this.client.beta.messages.create({
          model: model.id,
          max_tokens: MAX_TOKENS,
          system: req.system,
          messages,
          tools,
          tool_choice: { type: "auto" },
          output_config: { effort: req.agent.role === "manager" ? "high" : "medium" },
          ...(withFallback ? { betas: ["server-side-fallback-2026-07-01"], fallbacks: "default" as const } : {}),
        });
      } catch (e) {
        await ctx.release(hold.id); // no usage reported; the SDK already retried transient errors
        throw e;
      }
      const usage: StepUsage = {
        model: response.model,
        input_tokens: response.usage.input_tokens,
        output_tokens: response.usage.output_tokens,
        cache_read_tokens: response.usage.cache_read_input_tokens ?? 0,
        cost_usd: costOf(response.model, response.usage),
      };
      await ctx.settle(hold.id, usage);
      spent += usage.cost_usd;

      const text = response.content.filter((b): b is Anthropic.Beta.Messages.BetaTextBlock => b.type === "text").map((b) => b.text).join("\n").trim();
      if (text) lastText = text;
      if (response.stop_reason === "refusal") return { final_text: "", stopped: "refusal" };
      if (response.stop_reason === "max_tokens") return { final_text: lastText, stopped: "max_tokens" };
      messages.push({ role: "assistant", content: response.content as Anthropic.Beta.Messages.BetaContentBlockParam[] });
      if (response.stop_reason === "pause_turn") continue; // server tool loop resumes on the next call
      const calls = response.content.filter((b): b is Anthropic.Beta.Messages.BetaToolUseBlock => b.type === "tool_use");
      if (response.stop_reason !== "tool_use" || !calls.length) return { final_text: lastText, stopped: "end_turn" };

      const results: Anthropic.Beta.Messages.BetaToolResultBlockParam[] = [];
      for (const call of calls) {
        const out = await ctx.callTool(call.name, call.input);
        results.push({ type: "tool_result", tool_use_id: call.id, content: out.content, is_error: !out.ok });
      }
      messages.push({ role: "user", content: results });
    }
    return { final_text: lastText, stopped: "iteration_cap" };
  }
}
