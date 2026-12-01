// Record from the microphone and send the audio to /api/voice/transcribe.
// Works only over HTTPS (or localhost), browsers block the microphone otherwise.
import { api } from '#lib/api';

export class Recorder {
	private rec: MediaRecorder | null = null;
	private chunks: Blob[] = [];

	static supported(): boolean {
		return typeof MediaRecorder !== 'undefined' && !!navigator.mediaDevices?.getUserMedia;
	}

	async start() {
		const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
		this.chunks = [];
		this.rec = new MediaRecorder(stream);
		this.rec.ondataavailable = (e) => e.data.size && this.chunks.push(e.data);
		this.rec.start();
	}

	/** Stop and return the recognised text. */
	stop(): Promise<string> {
		return new Promise((resolve, reject) => {
			const rec = this.rec;
			if (!rec) return resolve('');
			rec.onstop = async () => {
				rec.stream.getTracks().forEach((tr) => tr.stop());
				const blob = new Blob(this.chunks, { type: rec.mimeType || 'audio/webm' });
				const form = new FormData();
				form.append('file', blob, 'audio.webm');
				try {
					resolve((await api.post<{ text: string }>('/voice/transcribe', form)).text);
				} catch (e) {
					reject(e);
				}
			};
			rec.stop();
			this.rec = null;
		});
	}
}

export async function speak(text: string) {
	const wav = await api.post<Blob>('/voice/speak', { text });
	const audio = new Audio(URL.createObjectURL(wav));
	await audio.play();
}
