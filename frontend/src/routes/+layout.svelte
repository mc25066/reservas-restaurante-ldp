<script lang="ts">
	import '../app.css';
	import favicon from '$lib/assets/favicon.svg';

	let { children } = $props();
</script>

<svelte:head>
	<meta name="color-scheme" content="light dark" />
	<link rel="icon" href={favicon} />
	<title>Reservas Restaurante</title>
	<script>
		const themeKey = 'reservas-theme';
		const stored = localStorage.getItem(themeKey);
		const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
		const theme = stored === 'light' || stored === 'dark' ? stored : prefersDark ? 'dark' : 'light';
		document.documentElement.dataset.theme = theme;
		document.documentElement.style.colorScheme = theme;
	</script>
</svelte:head>

{@render children()}
