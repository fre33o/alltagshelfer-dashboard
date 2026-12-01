// Tiny fetch wrapper for the backend. All endpoints live under /api.
import { goto } from '$app/navigation';

export class ApiError extends Error {
	constructor(
		public status: number,
		public code: string
	) {
		super(code);
	}
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
	let r: Response;
	try {
		r = await fetch(`/api${path}`, {
			method,
			headers: body !== undefined && !(body instanceof FormData) ? { 'content-type': 'application/json' } : {},
			body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body),
			credentials: 'same-origin'
		});
	} catch {
		throw new ApiError(0, 'offline');
	}
	if (r.status === 401 && !path.startsWith('/auth/')) {
		goto('/login');
		throw new ApiError(401, 'not_logged_in');
	}
	if (!r.ok) {
		let code = 'error';
		try {
			code = (await r.json()).detail ?? code;
		} catch {
			/* not json */
		}
		throw new ApiError(r.status, typeof code === 'string' ? code : 'error');
	}
	const type = r.headers.get('content-type') ?? '';
	return (type.includes('json') ? r.json() : r.blob()) as Promise<T>;
}

export const api = {
	get: <T>(p: string) => call<T>('GET', p),
	post: <T>(p: string, b?: unknown) => call<T>('POST', p, b ?? {}),
	put: <T>(p: string, b?: unknown) => call<T>('PUT', p, b ?? {}),
	patch: <T>(p: string, b?: unknown) => call<T>('PATCH', p, b ?? {}),
	del: <T>(p: string) => call<T>('DELETE', p)
};

export type Me = {
	id: string;
	name: string;
	role: 'admin' | 'member';
	color: string;
	language: 'de' | 'en';
	household: string;
	modules: string[];
	ai: boolean;
};
