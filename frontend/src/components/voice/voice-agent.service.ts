import axios from "axios";
import { VoiceAgentResponse } from "./voice-agent.types";

const AI_BASE_URL = process.env.NEXT_PUBLIC_AI_URL || "http://127.0.0.1:8001";

export class VoiceAgentService {
  /**
   * Sends voice transcription to FastAPI backend to get intelligent Gemini tool-directed response.
   */
  static async sendCommand(
    message: string,
    accessToken?: string | null,
    userContext?: any,
    conversationHistory?: Array<{ sender: string; text: string }>,
    sessionId?: string
  ): Promise<VoiceAgentResponse> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };

    if (accessToken) {
      headers["Authorization"] = `Bearer ${accessToken}`;
    }

    const response = await axios.post<VoiceAgentResponse>(
      `${AI_BASE_URL}/api/v1/ai/voice/command`,
      {
        message,
        user_context: userContext || null,
        conversation_history: conversationHistory || null,
        session_id: sessionId || null,
      },
      { headers, timeout: 25000 }
    );

    return response.data;
  }

  /**
   * Fetches personalized welcome greeting.
   */
  static async getWelcomeGreeting(userContext?: any): Promise<string> {
    try {
      const response = await axios.post<{ message: string }>(
        `${AI_BASE_URL}/api/v1/ai/voice/welcome`,
        { user_context: userContext || null },
        { timeout: 5000 }
      );
      return response.data.message;
    } catch {
      return "Welcome to NEXORA! Your intelligent workspace is ready. How can I help you today?";
    }
  }

  /**
   * Synthesizes speech using the browser's speech synthesis engine.
   */
  static speak(
    text: string,
    onStart?: () => void,
    onEnd?: () => void,
    onError?: () => void
  ): SpeechSynthesisUtterance | null {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      if (onError) onError();
      return null;
    }

    try {
      window.speechSynthesis.cancel(); // Stop any pending utterances

      // Clean spoken text: strip code blocks, raw JSON, markdown bold/bullets, and URLs
      let spokenText = text
        .replace(/```(?:json)?[\s\S]*?```/gi, "")
        .replace(/`([^`]+)`/g, "$1")
        .replace(/\{"tool"[\s\S]*?\}/gi, "")
        .replace(/https?:\/\/\S+/g, "")
        .replace(/[*#_~]/g, "")
        .replace(/\s+/g, " ")
        .trim();

      if (!spokenText) {
        spokenText = "Here are the results.";
      }

      // Browser engine resume check (crucial for Chrome/Edge which pause inactive speech)
      if (window.speechSynthesis.paused) {
        window.speechSynthesis.resume();
      }

      const utterance = new SpeechSynthesisUtterance(spokenText);
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;

      const pickVoice = () => {
        const voices = window.speechSynthesis.getVoices();
        // Priority: Natural/Online/Neural human-like voices (Edge Natural, Google US, Safari Samantha)
        const preferredVoice =
          voices.find(
            (v) =>
              v.lang.startsWith("en") &&
              (v.name.includes("Online (Natural)") ||
                v.name.includes("Natural") ||
                v.name.includes("Neural") ||
                v.name.includes("Google US English") ||
                v.name.includes("Samantha"))
          ) ||
          voices.find(
            (v) =>
              v.lang.startsWith("en") &&
              (v.name.includes("Google") || v.name.includes("Microsoft"))
          ) ||
          voices.find((v) => v.lang.startsWith("en"));

        if (preferredVoice) {
          utterance.voice = preferredVoice;
        }
      };

      pickVoice();

      // Chrome/Edge keep-alive timer for speech longer than a few seconds
      let keepAliveInterval: any = null;

      utterance.onstart = () => {
        keepAliveInterval = setInterval(() => {
          if (window.speechSynthesis.speaking) {
            window.speechSynthesis.pause();
            window.speechSynthesis.resume();
          } else {
            clearInterval(keepAliveInterval);
          }
        }, 10000);

        if (onStart) onStart();
      };

      utterance.onend = () => {
        if (keepAliveInterval) clearInterval(keepAliveInterval);
        if (onEnd) onEnd();
      };

      utterance.onerror = (e) => {
        if (keepAliveInterval) clearInterval(keepAliveInterval);
        console.warn("SpeechSynthesis error:", e);
        if (onError) onError();
        if (onEnd) onEnd();
      };

      window.speechSynthesis.speak(utterance);
      return utterance;
    } catch (err) {
      console.warn("Speech error:", err);
      if (onError) onError();
      return null;
    }
  }

  /**
   * Halts any active audio output immediately.
   */
  static stopSpeaking(): void {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
  }
}
