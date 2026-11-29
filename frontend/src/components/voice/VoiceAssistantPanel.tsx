"use client";

import { useEffect, useRef, useState } from "react";
import {
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  X,
  Trash2,
  Send,
  Sparkles,
  ArrowRight,
  Loader2,
} from "lucide-react";
import { VoiceMessage, VoiceState } from "./voice-agent.types";
import VoiceWaveform from "./VoiceWaveform";

type VoiceAssistantPanelProps = {
  isOpen: boolean;
  onClose: () => void;
  messages: VoiceMessage[];
  state: VoiceState;
  transcript: string;
  isMuted: boolean;
  onToggleMute: () => void;
  isListening: boolean;
  onToggleListening: () => void;
  onStopSpeaking: () => void;
  onClearHistory: () => void;
  onSendMessage: (text: string) => void;
  onNavigate: (route: string) => void;
  error: string | null;
  autoGreetingEnabled: boolean;
  onToggleAutoGreeting: () => void;
  onCancelAutoSend?: () => void;
};

export default function VoiceAssistantPanel({
  isOpen,
  onClose,
  messages,
  state,
  transcript,
  isMuted,
  onToggleMute,
  isListening,
  onToggleListening,
  onStopSpeaking,
  onClearHistory,
  onSendMessage,
  onNavigate,
  error,
  autoGreetingEnabled,
  onToggleAutoGreeting,
  onCancelAutoSend,
}: VoiceAssistantPanelProps) {
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [inputValue, setInputValue] = useState("");

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, transcript, isOpen]);

  // Sync real-time speech transcript to input field for transparent review and editing
  useEffect(() => {
    if (transcript) {
      setInputValue(transcript);
    }
  }, [transcript]);

  if (!isOpen) return null;

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const val = inputValue.trim();
    if (val) {
      onSendMessage(val);
      setInputValue("");
    }
  };

  return (
    <div
      role="dialog"
      aria-label="NEXORA Voice Assistant"
      className="fixed bottom-20 right-4 z-50 flex h-[580px] w-[390px] max-w-[calc(100vw-2rem)] flex-col rounded-2xl border border-slate-800 bg-slate-900/95 shadow-2xl backdrop-blur-xl transition-all duration-300 ease-out sm:right-6"
    >
      {/* Header */}
      <div className="flex shrink-0 items-center justify-between border-b border-slate-800 px-4 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
            <Sparkles size={16} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-white">NEXORA Voice</span>
              <span
                className={`h-2 w-2 rounded-full ${
                  state === "listening"
                    ? "bg-cyan-400 animate-pulse"
                    : state === "speaking"
                    ? "bg-purple-400 animate-pulse"
                    : state === "processing"
                    ? "bg-amber-400 animate-spin"
                    : "bg-emerald-400"
                }`}
              />
            </div>
            <p className="text-[11px] text-slate-400 capitalize">
              {state === "listening"
                ? "Listening..."
                : state === "speaking"
                ? "Speaking response..."
                : state === "processing"
                ? "Analyzing with Gemini..."
                : "Active & Ready"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          {/* Audio voice mute toggle */}
          <button
            type="button"
            onClick={onToggleMute}
            title={isMuted ? "Enable Voice Output" : "Mute Voice Output"}
            aria-label={isMuted ? "Enable Voice Output" : "Mute Voice Output"}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white transition"
          >
            {isMuted ? <VolumeX size={16} /> : <Volume2 size={16} />}
          </button>

          {/* Clear history */}
          <button
            type="button"
            onClick={onClearHistory}
            title="Clear Conversation"
            aria-label="Clear Conversation"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-200 transition"
          >
            <Trash2 size={16} />
          </button>

          {/* Close / minimize */}
          <button
            type="button"
            onClick={onClose}
            title="Close Assistant"
            aria-label="Close Assistant"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white transition"
          >
            <X size={18} />
          </button>
        </div>
      </div>

      {/* Waveform Banner */}
      <div className="flex items-center justify-between border-b border-slate-800/80 bg-slate-950/40 px-4 py-2">
        <div className="flex items-center gap-2">
          <VoiceWaveform state={state} />
        </div>
        <div className="flex items-center gap-3">
          {state === "speaking" && (
            <button
              type="button"
              onClick={onStopSpeaking}
              className="rounded-md bg-purple-500/20 px-2 py-0.5 text-[11px] font-medium text-purple-300 hover:bg-purple-500/30 transition"
            >
              Stop Speaking
            </button>
          )}
          <label className="flex items-center gap-1.5 text-[11px] text-slate-400 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={autoGreetingEnabled}
              onChange={onToggleAutoGreeting}
              className="h-3 w-3 rounded border-slate-700 bg-slate-800 text-cyan-500 focus:ring-0"
            />
            Auto-greet
          </label>
        </div>
      </div>

      {/* Error notification if any */}
      {error && (
        <div className="mx-3 mt-2 rounded-lg border border-red-500/30 bg-red-950/40 px-3 py-2 text-xs text-red-300">
          {error}
        </div>
      )}

      {/* Messages area */}
      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-3 text-sm">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
            <Mic className="mb-2 text-slate-600" size={32} />
            <p className="text-xs font-medium text-slate-400">Say or ask anything!</p>
            <p className="mt-1 text-[11px] text-slate-500 max-w-[220px]">
              "Open employees", "Show projects", "Find customers", or "Search documents".
            </p>
          </div>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              className={`flex flex-col ${
                m.sender === "user" ? "items-end" : "items-start"
              }`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs sm:text-[13px] leading-relaxed ${
                  m.sender === "user"
                    ? "bg-cyan-600 text-white rounded-br-xs"
                    : "bg-slate-800/90 text-slate-200 border border-slate-700/60 rounded-bl-xs"
                }`}
              >
                <p className="select-text">{m.text}</p>

                {/* Direct quick navigation button if action occurred */}
                {m.action === "navigate" && m.actionData?.route && (
                  <div className="pt-2">
                    <button
                      type="button"
                      onClick={() => onNavigate(m.actionData.route)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-400/40 bg-cyan-950/70 px-3 py-1 text-[11px] font-semibold text-cyan-300 hover:bg-cyan-900/80 transition"
                    >
                      Open {m.actionData.page ? m.actionData.page.charAt(0).toUpperCase() + m.actionData.page.slice(1) : "Page"} <ArrowRight size={12} />
                    </button>
                  </div>
                )}
              </div>
              <span className="mt-0.5 px-1 text-[10px] text-slate-500">
                {new Date(m.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </span>
            </div>
          ))
        )}

        {/* Live speech transcription bubble */}
        {isListening && transcript && (
          <div className="flex flex-col items-end">
            <div className="max-w-[85%] rounded-2xl rounded-br-xs bg-cyan-950/60 border border-cyan-500/40 px-3.5 py-2 text-xs italic text-cyan-200">
              <span className="font-semibold not-italic text-[11px] text-cyan-400 block mb-0.5">Hearing voice:</span>
              "{transcript}"
            </div>
          </div>
        )}

        {state === "processing" && (
          <div className="flex items-center gap-2 text-xs text-purple-300">
            <Loader2 size={13} className="animate-spin" />
            <span>Thinking with Gemini...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Bottom Controls / Mic toggle / Text fallback */}
      <div className="shrink-0 border-t border-slate-800 p-3 bg-slate-950/60">
        <form onSubmit={handleFormSubmit} className="flex items-center gap-2">
          {/* Mic Button */}
          <button
            type="button"
            onClick={onToggleListening}
            aria-label={isListening ? "Stop listening" : "Start speaking"}
            title={isListening ? "Stop listening" : "Click to speak"}
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition duration-200 shadow-md ${
              isListening
                ? "bg-red-500 text-white hover:bg-red-600 animate-bounce"
                : "bg-cyan-500 text-slate-950 hover:bg-cyan-400"
            }`}
          >
            {isListening ? <MicOff size={18} /> : <Mic size={18} />}
          </button>

          {/* Text Input */}
          <input
            ref={inputRef}
            type="text"
            value={inputValue}
            onChange={(e) => {
              setInputValue(e.target.value);
              onCancelAutoSend?.();
            }}
            onFocus={() => {
              onCancelAutoSend?.();
            }}
            placeholder={isListening ? "Hearing voice... (edit or press Enter)" : "Ask or speak command..."}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
          />

          {/* Send text button */}
          <button
            type="submit"
            aria-label="Send message"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white transition"
          >
            <Send size={15} />
          </button>
        </form>
      </div>
    </div>
  );
}
