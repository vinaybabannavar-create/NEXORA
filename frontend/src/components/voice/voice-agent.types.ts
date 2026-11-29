export type VoiceMessage = {
  id: string;
  sender: "user" | "agent";
  text: string;
  timestamp: Date;
  action?: string;
  actionData?: any;
};

export type VoiceState = "idle" | "listening" | "processing" | "speaking";

export type VoiceAgentResponse = {
  reply: string;
  action?: string;
  action_data?: any;
  tool_executed?: string;
};
