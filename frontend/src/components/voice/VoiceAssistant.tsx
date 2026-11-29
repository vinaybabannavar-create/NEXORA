"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { Mic, Sparkles, Volume2 } from "lucide-react";
import { useAuthStore } from "@/store/auth-store";
import { VoiceAgentService } from "./voice-agent.service";
import VoiceAssistantPanel from "./VoiceAssistantPanel";
import { VoiceMessage, VoiceState } from "./voice-agent.types";

export default function VoiceAssistant() {
  const router = useRouter();
  const accessToken = useAuthStore((state) => state.accessToken);

  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<VoiceMessage[]>([]);
  const [state, setState] = useState<VoiceState>("idle");
  const [transcript, setTranscript] = useState("");
  const [isListening, setIsListening] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAutoplayPrompt, setShowAutoplayPrompt] = useState(false);
  const [autoGreetingEnabled, setAutoGreetingEnabled] = useState(true);

  const recognitionRef = useRef<any>(null);
  const currentUtteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const isSpeechSupported = useRef(false);
  const autoSendTimerRef = useRef<any>(null);
  const isSubmittingRef = useRef(false);
  const sessionIdRef = useRef<string>("sess-" + Math.random().toString(36).substring(2, 9));

  // Initialize session ID
  useEffect(() => {
    if (typeof window === "undefined") return;
    let sess = sessionStorage.getItem("nexora_voice_session");
    if (!sess) {
      sess = "sess-" + Math.random().toString(36).substring(2, 9);
      sessionStorage.setItem("nexora_voice_session", sess);
    }
    sessionIdRef.current = sess;
  }, []);

  // 1. Load preferences and handle automatic welcome greeting
  useEffect(() => {
    if (typeof window === "undefined") return;

    // Check preference
    const savedGreetingPref = localStorage.getItem("nexora_voice_autogreet");
    if (savedGreetingPref !== null) {
      setAutoGreetingEnabled(savedGreetingPref === "true");
    }

    const savedMutePref = localStorage.getItem("nexora_voice_muted");
    if (savedMutePref !== null) {
      setIsMuted(savedMutePref === "true");
    }

    // Fetch welcome greeting only once when messages list is empty
    VoiceAgentService.getWelcomeGreeting().then((welcomeText) => {
      setMessages((prev) => {
        if (prev.length > 0) return prev;
        return [
          {
            id: "welcome-" + Date.now(),
            sender: "agent",
            text: welcomeText,
            timestamp: new Date(),
          },
        ];
      });

      // Only speak once per session if autogreet is enabled
      const greetedInSession = sessionStorage.getItem("nexora_voice_greeted");
      if (!greetedInSession && savedGreetingPref !== "false" && savedMutePref !== "true") {
        sessionStorage.setItem("nexora_voice_greeted", "true");

        currentUtteranceRef.current = VoiceAgentService.speak(
          welcomeText,
          () => setState("speaking"),
          () => setState("idle"),
          () => {
            // Autoplay blocked by browser policy without prior user click
            setShowAutoplayPrompt(true);
            setState("idle");
          }
        );
      }
    });
  }, [accessToken]);

  // 2. Setup speech recognition
  useEffect(() => {
    if (typeof window === "undefined") return;

    const SpeechRecognition =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;

    if (SpeechRecognition) {
      isSpeechSupported.current = true;
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = "en-US";

      recognition.onstart = () => {
        setIsListening(true);
        setState("listening");
        setError(null);
      };

      recognition.onresult = (event: any) => {
        let fullTranscript = "";
        for (let i = 0; i < event.results.length; i++) {
          fullTranscript += event.results[i][0].transcript;
        }
        const trimmed = fullTranscript.trim();
        setTranscript(trimmed);

        // If final recognized
        const lastResult = event.results[event.results.length - 1];
        if (lastResult.isFinal && trimmed) {
          if (autoSendTimerRef.current) {
            clearTimeout(autoSendTimerRef.current);
          }
          // Debounce 1.4s allowing user to review or edit before automated sending
          autoSendTimerRef.current = setTimeout(() => {
            handleSendMessage(trimmed);
            setTranscript("");
          }, 1400);
        }
      };

      recognition.onerror = (event: any) => {
        console.warn("Speech recognition error:", event.error);
        if (event.error === "not-allowed") {
          setError("Microphone permission was denied. Please allow microphone access in your browser.");
        } else if (event.error !== "no-speech") {
          setError(`Voice input error: ${event.error}`);
        }
        setIsListening(false);
        setState("idle");
      };

      recognition.onend = () => {
        setIsListening(false);
        if (state === "listening") {
          setState("idle");
        }
      };

      recognitionRef.current = recognition;
    } else {
      isSpeechSupported.current = false;
    }

    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {}
      }
      VoiceAgentService.stopSpeaking();
    };
  }, []);

  const stopSpeaking = useCallback(() => {
    VoiceAgentService.stopSpeaking();
    setState("idle");
  }, []);

  const handleSendMessage = async (text: string) => {
    const cleanText = text.trim();
    if (!cleanText || isSubmittingRef.current) return;
    isSubmittingRef.current = true;

    if (autoSendTimerRef.current) {
      clearTimeout(autoSendTimerRef.current);
      autoSendTimerRef.current = null;
    }

    // Interrupt any active speaking when user enters/speaks command
    stopSpeaking();

    // Append user message
    const userMsg: VoiceMessage = {
      id: "user-" + Date.now(),
      sender: "user",
      text: cleanText,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setTranscript("");
    setState("processing");
    setError(null);

    try {
      const historyPayload = messages.slice(-8).map((m) => ({
        sender: m.sender,
        text: m.text,
      }));

      const response = await VoiceAgentService.sendCommand(
        cleanText,
        accessToken,
        null,
        historyPayload,
        sessionIdRef.current
      );

      const agentMsg: VoiceMessage = {
        id: "agent-" + Date.now(),
        sender: "agent",
        text: response.reply,
        timestamp: new Date(),
        action: response.action,
        actionData: response.action_data,
      };

      setMessages((prev) => [...prev, agentMsg]);

      // Handle navigation action
      if (response.action === "navigate" && response.action_data?.route) {
        const dest = response.action_data.route;
        setTimeout(() => {
          router.push(dest);
        }, 800);
      }

      // Spoken response
      if (!isMuted) {
        currentUtteranceRef.current = VoiceAgentService.speak(
          response.reply,
          () => setState("speaking"),
          () => setState("idle"),
          () => setState("idle")
        );
      } else {
        setState("idle");
      }
    } catch (err: any) {
      console.error("Voice command error:", err);
      const fallbackReply = "I encountered an error connecting to the voice service. Please try again.";
      setMessages((prev) => [
        ...prev,
        {
          id: "err-" + Date.now(),
          sender: "agent",
          text: fallbackReply,
          timestamp: new Date(),
        },
      ]);
      setError("Unable to process request with voice service.");
      setState("idle");
    } finally {
      isSubmittingRef.current = false;
    }
  };

  const toggleListening = () => {
    if (!isSpeechSupported.current) {
      setError("Speech recognition is not supported in this browser. You can type commands directly.");
      setIsOpen(true);
      return;
    }

    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
      setState("idle");
    } else {
      stopSpeaking();
      try {
        recognitionRef.current?.start();
        setIsOpen(true);
      } catch (e: any) {
        console.warn("Could not start recognition:", e);
      }
    }
  };

  const toggleMute = () => {
    const next = !isMuted;
    setIsMuted(next);
    localStorage.setItem("nexora_voice_muted", String(next));
    if (next) {
      stopSpeaking();
    }
  };

  const toggleAutoGreeting = () => {
    const next = !autoGreetingEnabled;
    setAutoGreetingEnabled(next);
    localStorage.setItem("nexora_voice_autogreet", String(next));
  };

  const clearHistory = () => {
    setMessages([]);
    stopSpeaking();
  };

  // Only render for authenticated users in the workspace
  if (!accessToken) return null;

  return (
    <>
      {/* 1. Autoplay notification banner if browser blocked initial speech */}
      {showAutoplayPrompt && (
        <div className="fixed bottom-24 right-6 z-50 flex items-center gap-3 rounded-xl border border-cyan-500/40 bg-slate-900/95 p-3.5 shadow-2xl backdrop-blur-md">
          <Volume2 className="text-cyan-400" size={18} />
          <p className="text-xs text-slate-200">
            NEXORA Voice is ready. Click to enable sound.
          </p>
          <button
            type="button"
            onClick={() => {
              setShowAutoplayPrompt(false);
              const lastAgentMsg = messages.findLast((m) => m.sender === "agent");
              if (lastAgentMsg) {
                VoiceAgentService.speak(lastAgentMsg.text);
              }
            }}
            className="rounded-lg bg-cyan-500 px-2.5 py-1 text-xs font-semibold text-slate-950 hover:bg-cyan-400 transition"
          >
            Enable Audio
          </button>
        </div>
      )}

      {/* 2. Floating Action Button at Bottom-Right */}
      <div className="fixed bottom-6 right-6 z-50">
        <button
          type="button"
          onClick={() => {
            setIsOpen(!isOpen);
          }}
          title="NEXORA Voice Assistant"
          aria-label="Toggle NEXORA Voice Assistant"
          className={`group relative flex h-14 w-14 items-center justify-center rounded-2xl border transition-all duration-300 shadow-2xl ${
            isOpen
              ? "border-cyan-400/50 bg-cyan-500 text-slate-950 shadow-cyan-500/30 rotate-90"
              : state === "listening"
              ? "border-red-400/60 bg-red-500 text-white shadow-red-500/30 scale-105"
              : state === "speaking"
              ? "border-purple-400/60 bg-purple-600 text-white shadow-purple-500/30 animate-pulse"
              : "border-slate-700/80 bg-slate-900/95 text-cyan-400 hover:border-cyan-400/60 hover:bg-slate-800 shadow-black/60 hover:scale-105"
          }`}
        >
          {state === "listening" ? (
            <Mic size={24} className="animate-pulse" />
          ) : isOpen ? (
            <Sparkles size={24} />
          ) : (
            <>
              <Mic size={23} />
              <span className="absolute -top-1 -right-1 flex h-3.5 w-3.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3.5 w-3.5 bg-cyan-500"></span>
              </span>
            </>
          )}
        </button>
      </div>

      {/* 3. Expandable Voice Assistant Panel */}
      <VoiceAssistantPanel
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
        messages={messages}
        state={state}
        transcript={transcript}
        isMuted={isMuted}
        onToggleMute={toggleMute}
        isListening={isListening}
        onToggleListening={toggleListening}
        onStopSpeaking={stopSpeaking}
        onClearHistory={clearHistory}
        onSendMessage={handleSendMessage}
        onNavigate={(route) => {
          router.push(route);
          setIsOpen(false);
        }}
        error={error}
        autoGreetingEnabled={autoGreetingEnabled}
        onToggleAutoGreeting={toggleAutoGreeting}
        onCancelAutoSend={() => {
          if (autoSendTimerRef.current) {
            clearTimeout(autoSendTimerRef.current);
            autoSendTimerRef.current = null;
          }
        }}
      />
    </>
  );
}
