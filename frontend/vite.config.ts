import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// single page app: every unknown path falls back to index.html
			adapter: adapter({ fallback: 'index.html' }),
			prerender: { entries: [] }
		})
	],
	server: {
		port: 5173,
		// during development the backend runs on port 8787 (see docs)
		proxy: { '/api': { target: 'http://127.0.0.1:8787', changeOrigin: false } }
	}
});
