<script lang="ts">
	import { goto } from '$app/navigation';
	import {
		buildMonthGrid,
		DIAS_SEMANA,
		formatFecha,
		formatMesAnio,
		groupReservasByDate,
		isoDate
	} from '$lib/admin/format';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();

	const today = new Date();
	let year = $state(today.getFullYear());
	let month = $state(today.getMonth());
	let selectedDate = $state<string | null>(null);
	let showMonthPicker = $state(false);
	let monthPickerYear = $state(today.getFullYear());

	const MONTHS = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];

	const byDate = $derived(groupReservasByDate(data.reservas));
	const grid = $derived(buildMonthGrid(year, month));
	const selectedReservas = $derived(selectedDate ? byDate.get(selectedDate) ?? [] : []);
	const totalReservas = $derived(data.reservas.length);
	const diasConReservas = $derived(byDate.size);
	const reservasDelMesVisible = $derived(
		data.reservas.filter((reserva) => {
			const [resYear, resMonth] = reserva.fecha.split('-').map(Number);
			return resYear === year && resMonth === month + 1;
		}).length
	);
	const diaMasCargado = $derived(
		[...byDate.entries()].reduce<{ fecha: string | null; count: number }>(
			(best, [fecha, reservas]) =>
				reservas.length > best.count ? { fecha, count: reservas.length } : best,
			{ fecha: null, count: 0 }
		)
	);

	function prevMonth() {
		if (month === 0) {
			month = 11;
			year -= 1;
		} else {
			month -= 1;
		}
		selectedDate = null;
	}

	function nextMonth() {
		if (month === 11) {
			month = 0;
			year += 1;
		} else {
			month += 1;
		}
		selectedDate = null;
	}

	function selectDay(date: Date) {
		selectedDate = isoDate(date);
		showMonthPicker = false;
	}

	function goToToday() {
		year = today.getFullYear();
		month = today.getMonth();
		selectedDate = isoDate(today);
		showMonthPicker = false;
	}

	function closeDayModal() {
		selectedDate = null;
	}

	function onModalBackdropClick(event: MouseEvent) {
		if (event.target === event.currentTarget) {
			closeDayModal();
		}
	}

	function goToReservas() {
		goto('/admin/reservas');
	}
</script>

<section class="calendar-hero card">
	<div class="hero-copy">
		<p class="eyebrow">Panel de calendario</p>
		<h1>Supervisa la ocupación con la misma estética del onboarding</h1>
		<p class="hero-text">
			Visualiza la carga mensual, detecta los días con mayor demanda y abre el detalle en una vista
			más pulida.
		</p>
	</div>
	<div class="hero-stats">
		<div class="hero-stat">
			<span>Reservas activas</span>
			<strong>{totalReservas}</strong>
		</div>
		<div class="hero-stat">
			<span>Días con reservas</span>
			<strong>{diasConReservas}</strong>
		</div>
		<div class="hero-stat">
			<span>Mes visible</span>
			<strong>{reservasDelMesVisible}</strong>
		</div>
		<div class="hero-stat">
			<span>Pico</span>
			<strong>{diaMasCargado.count}</strong>
			<small>{diaMasCargado.fecha ? formatFecha(diaMasCargado.fecha) : 'Sin datos'}</small>
		</div>
	</div>
</section>

<section class="card calendar-card">
	<div class="section-heading">
		<div>
			<p class="eyebrow">Vista mensual</p>
			<h2>Calendario de reservas</h2>
			<p class="muted">Haz clic en un día para ver el detalle y navegar al listado general si lo necesitas.</p>
		</div>
		<button type="button" class="secondary" onclick={goToReservas}>Ir al listado</button>
	</div>

	<div class="calendar-shell">
		<div class="calendar-toolbar">
			<div class="calendar-toolbar-group">
				<button type="button" class="secondary cal-arrow" onclick={prevMonth} aria-label="Mes anterior">‹</button>
				<button
					type="button"
					class="cal-month-btn"
					onclick={() => {
						showMonthPicker = !showMonthPicker;
						monthPickerYear = year;
					}}
				>
					{formatMesAnio(year, month)}
				</button>
				<button type="button" class="secondary cal-arrow" onclick={nextMonth} aria-label="Mes siguiente">›</button>
			</div>
			<button type="button" class="secondary" onclick={goToToday}>Hoy</button>
		</div>

		{#if showMonthPicker}
			<div class="month-picker">
				<div class="month-picker-nav">
					<button type="button" class="secondary" onclick={() => (monthPickerYear -= 1)}>‹</button>
					<span>{monthPickerYear}</span>
					<button type="button" class="secondary" onclick={() => (monthPickerYear += 1)}>›</button>
				</div>
				<div class="month-picker-grid">
					{#each MONTHS as monthLabel, monthIndex (monthLabel)}
						<button
							type="button"
							class="month-cell"
							class:active={monthPickerYear === year && monthIndex === month}
							onclick={() => {
								year = monthPickerYear;
								month = monthIndex;
								showMonthPicker = false;
							}}
						>
							{monthLabel}
						</button>
					{/each}
				</div>
			</div>
		{/if}

		<div class="calendar-grid" role="grid" aria-label="Calendario de reservas">
			{#each DIAS_SEMANA as dia (dia)}
				<div class="calendar-weekday" role="columnheader">{dia}</div>
			{/each}
			{#each grid as cell, index (index)}
				{#if cell}
					{@const key = isoDate(cell)}
					{@const count = byDate.get(key)?.length ?? 0}
					{@const isToday = key === isoDate(today)}
					{@const isSelected = selectedDate === key}
					<button
						type="button"
						class="calendar-day"
						class:today={isToday}
						class:selected={isSelected}
						class:has-reservas={count > 0}
						onclick={() => selectDay(cell)}
					>
						<span class="day-number">{cell.getDate()}</span>
						<span class="day-badge">
							{#if count > 0}
								{count} reserva{count === 1 ? '' : 's'}
							{:else}
								Sin reservas
							{/if}
						</span>
					</button>
				{:else}
					<div class="calendar-day empty" aria-hidden="true"></div>
				{/if}
			{/each}
		</div>
	</div>
</section>

{#if selectedDate}
	<div class="calendar-modal-backdrop" role="presentation" onclick={onModalBackdropClick}>
		<div class="calendar-modal card" role="dialog" aria-modal="true" aria-labelledby="calendar-day-title">
			<div class="calendar-modal-header">
				<div>
					<p class="eyebrow">Detalle del día</p>
					<h2 id="calendar-day-title">{formatFecha(selectedDate)}</h2>
					<p class="muted">{selectedReservas.length} reserva{selectedReservas.length === 1 ? '' : 's'} programada{selectedReservas.length === 1 ? '' : 's'}.</p>
				</div>
				<div class="actions-row">
					<button type="button" class="secondary" onclick={goToReservas}>Ver listado</button>
					<button type="button" class="secondary" onclick={closeDayModal}>Cerrar</button>
				</div>
			</div>

			{#if selectedReservas.length === 0}
				<div class="empty-state">
					<h3>Sin reservas</h3>
					<p class="muted">No hay actividad registrada para esta fecha.</p>
				</div>
			{:else}
				<div class="reserva-stack">
					{#each selectedReservas as reserva (reserva.id)}
						<article class="reserva-card">
							<div class="reserva-card-top">
								<div>
									<p class="reserva-turno">{reserva.turno_label}</p>
									<h3>{reserva.cliente}</h3>
								</div>
								<span class="mesa-chip">Mesa {reserva.numero_mesa}</span>
							</div>
							<div class="reserva-meta">
								<span>{reserva.personas} persona{reserva.personas === 1 ? '' : 's'}</span>
								<span>{reserva.telefono}</span>
								<span>{reserva.email}</span>
							</div>
						</article>
					{/each}
				</div>
			{/if}
		</div>
	</div>
{/if}

<style>
	.calendar-hero {
		display: grid;
		grid-template-columns: minmax(0, 1.6fr) minmax(18rem, 1fr);
		gap: 1.5rem;
		align-items: stretch;
		margin-bottom: 1.5rem;
	}

	.hero-copy h1 {
		margin: 0;
		font-size: clamp(2rem, 4vw, 3rem);
		line-height: 1.02;
		letter-spacing: -0.04em;
	}

	.hero-text {
		max-width: 54ch;
		color: var(--text-muted);
	}

	.eyebrow {
		margin: 0 0 0.55rem;
		font-size: 0.78rem;
		font-weight: 700;
		letter-spacing: 0.12em;
		text-transform: uppercase;
		color: var(--primary);
	}

	.hero-stats {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 0.85rem;
	}

	.hero-stat,
		.reserva-card,
		.empty-state {
		background: color-mix(in srgb, var(--surface-solid) 78%, transparent);
		border: 1px solid var(--border);
		box-shadow: var(--shadow-soft);
	}

	.hero-stat {
		border-radius: 18px;
		padding: 1rem;
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
	}

	.hero-stat span,
		.hero-stat small {
		color: var(--text-muted);
		font-size: 0.82rem;
	}

	.hero-stat strong {
		font-size: 1.45rem;
		line-height: 1;
	}

	.calendar-card {
		padding: 1.75rem;
	}

	.section-heading {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 1.3rem;
	}

	.section-heading h2,
		.calendar-modal-header h2,
		.reserva-card h3 {
		margin: 0;
	}

	.calendar-shell {
		padding: 1rem;
		border-radius: 22px;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface-solid) 74%, transparent);
		box-shadow: var(--shadow-soft);
	}

	.calendar-toolbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.8rem;
		margin-bottom: 0.8rem;
	}

	.calendar-toolbar-group {
		display: flex;
		align-items: center;
		gap: 0.7rem;
	}

	.cal-arrow {
		padding-inline: 0.8rem;
		font-size: 1.1rem;
	}

	.cal-month-btn {
		background: color-mix(in srgb, var(--surface-solid) 84%, transparent);
		border: 1px solid var(--border-strong);
		box-shadow: none;
		color: var(--text);
		text-transform: capitalize;
	}

	.month-picker {
		padding: 1rem;
		border-radius: 18px;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface-solid) 86%, transparent);
		margin-bottom: 0.85rem;
	}

	.month-picker-nav {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 0.85rem;
		font-weight: 700;
	}

	.month-picker-grid {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 0.45rem;
	}

	.month-cell {
		padding: 0.65rem 0.4rem;
		border-radius: 14px;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface-solid) 90%, transparent);
		box-shadow: none;
		color: var(--text);
	}

	.month-cell.active {
		background: linear-gradient(180deg, var(--primary) 0%, var(--primary-hover) 100%);
		color: #fff;
	}

	.calendar-grid {
		display: grid;
		grid-template-columns: repeat(7, minmax(0, 1fr));
		gap: 0.45rem;
	}

	.calendar-weekday {
		font-size: 0.8rem;
		font-weight: 700;
		color: var(--text-muted);
		text-align: center;
		padding: 0.25rem 0 0.4rem;
	}

	.calendar-day {
		min-height: 5.2rem;
		border: 1px solid var(--border);
		border-radius: 18px;
		background: color-mix(in srgb, var(--surface-solid) 88%, transparent);
		padding: 0.75rem;
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		justify-content: space-between;
		cursor: pointer;
		text-align: left;
		box-shadow: none;
		color: var(--text);
	}

	.calendar-day.empty {
		border: none;
		background: transparent;
		cursor: default;
		min-height: 5.2rem;
	}

	.calendar-day.today {
		border-color: color-mix(in srgb, var(--primary) 55%, var(--border));
	}

	.calendar-day.selected {
		border-color: color-mix(in srgb, var(--primary) 55%, var(--border));
		box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 20%, transparent);
	}

	.calendar-day.has-reservas {
		background: color-mix(in srgb, var(--primary-soft) 75%, var(--surface-solid));
	}

	.day-number {
		font-size: 1rem;
		font-weight: 800;
	}

	.day-badge {
		font-size: 0.76rem;
		color: var(--text-muted);
		font-weight: 700;
	}

	.calendar-modal-backdrop {
		position: fixed;
		inset: 0;
		padding: 2rem 1rem;
		background: rgba(15, 23, 42, 0.48);
		backdrop-filter: blur(8px);
		display: grid;
		place-items: center;
		z-index: 30;
	}

	.calendar-modal {
		width: min(100%, 46rem);
		max-height: calc(100vh - 4rem);
		overflow: auto;
		padding: 1.35rem;
	}

	.calendar-modal-header {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		gap: 1rem;
		margin-bottom: 1rem;
	}

	.empty-state {
		padding: 1.2rem;
		border-radius: 18px;
	}

	.empty-state h3 {
		margin: 0 0 0.4rem;
	}

	.reserva-stack {
		display: flex;
		flex-direction: column;
		gap: 0.85rem;
	}

	.reserva-card {
		padding: 1rem;
		border-radius: 18px;
	}

	.reserva-card-top {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 0.75rem;
	}

	.reserva-turno {
		margin: 0 0 0.15rem;
		font-size: 0.78rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--primary);
	}

	.mesa-chip {
		display: inline-flex;
		align-items: center;
		padding: 0.4rem 0.7rem;
		border-radius: 999px;
		background: var(--primary-soft);
		color: var(--primary);
		font-weight: 700;
		font-size: 0.82rem;
	}

	.reserva-meta {
		display: flex;
		flex-wrap: wrap;
		gap: 0.55rem;
	}

	.reserva-meta span {
		display: inline-flex;
		align-items: center;
		padding: 0.35rem 0.65rem;
		border-radius: 999px;
		background: color-mix(in srgb, var(--surface-solid) 82%, transparent);
		border: 1px solid var(--border);
		color: var(--text-muted);
		font-size: 0.82rem;
	}

	@media (max-width: 960px) {
		.calendar-hero {
			grid-template-columns: 1fr;
		}
	}

	@media (max-width: 720px) {
		.section-heading,
		.calendar-toolbar,
		.calendar-toolbar-group,
		.calendar-modal-header,
		.reserva-card-top {
			flex-direction: column;
			align-items: stretch;
		}

		.hero-stats,
		.month-picker-grid {
			grid-template-columns: 1fr 1fr;
		}
	}

	@media (max-width: 560px) {
		.hero-stats,
		.month-picker-grid {
			grid-template-columns: 1fr;
		}

		.calendar-grid {
			gap: 0.3rem;
		}

		.calendar-day,
		.calendar-day.empty {
			min-height: 4.6rem;
		}
	}
</style>
