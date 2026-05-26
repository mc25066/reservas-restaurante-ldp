<script lang="ts">
	import { invalidateAll } from '$app/navigation';
	import MesaCanvas from '$lib/components/onboarding/MesaCanvas.svelte';
	import { ApiError } from '$lib/api/client';
	import {
		completarOnboarding,
		saveCalendario,
		saveMesas,
		saveTurnos,
		updateRestaurant
	} from '$lib/api/onboarding';
	import { nextMesaNumero } from '$lib/onboarding/mesas';
	import {
		buildMonthGrid,
		DIAS_SEMANA,
		formatFecha,
		formatMesAnio,
		isoDate,
		TURNOS
	} from '$lib/admin/format';
	import type {
		CalendarDayConfig,
		MesaConfig,
		MesaDeshabilitada,
		TurnoApi,
		TurnoConfig
	} from '$lib/api/types';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();

	type Paso = 'restaurant' | 'turnos' | 'mesas' | 'calendario' | 'completar';

	const pasos: { id: Paso; label: string }[] = [
		{ id: 'restaurant', label: 'Restaurante' },
		{ id: 'turnos', label: 'Turnos' },
		{ id: 'mesas', label: 'Mesas' },
		{ id: 'calendario', label: 'Calendario' },
		{ id: 'completar', label: 'Finalizar' }
	];

	const turnoLabels: Record<TurnoApi, string> = {
		MANANA: 'Mañana',
		TARDE: 'Tarde',
		NOCHE: 'Noche'
	};

	const turnoHints: Record<TurnoApi, string> = {
		MANANA: 'Perfecto para desayunos tardíos y primeras atenciones del día.',
		TARDE: 'Ideal para almuerzo, sobremesa y flujo de media jornada.',
		NOCHE: 'Enfocado en cenas, experiencias largas y mayor ambientación.'
	};

	const MONTHS = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];

	let paso = $state<Paso>('restaurant');
	let loading = $state(false);
	let error = $state('');
	let mensaje = $state('');

	// ── Restaurante ──────────────────────────────────────────────────────────────
	let restaurantForm = $state({
		nombre: data.restaurant.nombre,
		direccion: data.restaurant.direccion ?? '',
		acepta_reservas_externas: data.restaurant.acepta_reservas_externas ?? true
	});
	let pendingAceptaReservas = $state<boolean | null>(null);

	function toggleAceptaReservas(checked: boolean) {
		if (!checked && restaurantForm.acepta_reservas_externas) {
			pendingAceptaReservas = false;
		} else {
			restaurantForm.acepta_reservas_externas = checked;
			pendingAceptaReservas = null;
		}
	}

	function confirmarAceptaReservas() {
		if (pendingAceptaReservas !== null) {
			restaurantForm.acepta_reservas_externas = pendingAceptaReservas;
		}
		pendingAceptaReservas = null;
	}

	// ── Turnos ───────────────────────────────────────────────────────────────────
	let turnos = $state([...data.turnos]);

	function ordenarTurnos(items: TurnoConfig[]): TurnoConfig[] {
		const byTurno = new Map(items.map((item) => [item.turno, item]));
		return TURNOS.flatMap(({ value }) => {
			const turno = byTurno.get(value);
			return turno ? [turno] : [];
		});
	}

	const orderedTurnos = $derived(ordenarTurnos(turnos));

	function updateTurnoConfig(turnoId: TurnoApi, patch: Partial<TurnoConfig>) {
		turnos = turnos.map((turno) =>
			turno.turno === turnoId ? { ...turno, ...patch } : turno
		);
	}

	const activeTurnos = $derived(
		orderedTurnos.filter((t) => t.activo).map((t) => t.turno as TurnoApi)
	);

	function turnosSuperpuestos(): string | null {
		const activos = turnos.filter(
			(t) => t.activo && t.hora_inicio && t.hora_fin && t.hora_inicio < t.hora_fin
		);
		for (let i = 0; i < activos.length; i++) {
			for (let j = i + 1; j < activos.length; j++) {
				const a = activos[i];
				const b = activos[j];
				if (a.hora_inicio! < b.hora_fin! && b.hora_inicio! < a.hora_fin!) {
					return `${turnoLabels[a.turno]} y ${turnoLabels[b.turno]} tienen horarios superpuestos.`;
				}
			}
		}
		return null;
	}

	// ── Mesas ────────────────────────────────────────────────────────────────────
	let mesas = $state<MesaConfig[]>([...data.mesas]);
	let selectedMesa = $state<number | null>(mesas[0]?.numero ?? null);
	let nuevaEtiqueta = $state('');

	const mesaSeleccionada = $derived(mesas.find((m) => m.numero === selectedMesa) ?? null);
	const todasLasEtiquetas = $derived([...new Set(mesas.flatMap((m) => m.etiquetas ?? []))]);

	// ── Calendario ───────────────────────────────────────────────────────────────
	let calendario = $state<CalendarDayConfig[]>([...data.calendario]);

	const hoy = new Date();
	let calYear = $state(hoy.getFullYear());
	let calMonth = $state(hoy.getMonth());
	let showMonthPicker = $state(false);
	let monthPickerYear = $state(hoy.getFullYear());
	let selectedCalDate = $state<string | null>(null);

	type DiaEditor = {
		fecha: string;
		cerrado: boolean;
		nota: string;
		mesas_deshabilitadas: MesaDeshabilitada[];
	};

	let diaEnEdicion = $state<DiaEditor | null>(null);

	const calGrid = $derived(buildMonthGrid(calYear, calMonth));

	const calMap = $derived(
		new Map(calendario.map((d) => [d.fecha, d]))
	);

	const calendarStats = $derived({
		total: calendario.length,
		cerrados: calendario.filter((dia) => dia.cerrado).length,
		conNota: calendario.filter((dia) => Boolean(dia.nota)).length,
		conMesas: calendario.filter((dia) => (dia.mesas_deshabilitadas?.length ?? 0) > 0).length
	});

	function selectCalDay(fecha: string) {
		showMonthPicker = false;
		selectedCalDate = fecha;
		const existing = calMap.get(fecha);
		diaEnEdicion = {
			fecha,
			cerrado: existing?.cerrado ?? false,
			nota: existing?.nota ?? '',
			mesas_deshabilitadas: existing?.mesas_deshabilitadas
				? existing.mesas_deshabilitadas.map((d) => ({ ...d, turnos: [...d.turnos] }))
				: []
		};
	}

	function guardarDia() {
		if (!diaEnEdicion) return;
		const { fecha, cerrado, nota, mesas_deshabilitadas } = diaEnEdicion;
		const notaVal = nota.trim() || null;
		const meshDesh = mesas_deshabilitadas.length > 0 ? mesas_deshabilitadas : null;

		if (!cerrado && !notaVal && !meshDesh) {
			calendario = calendario.filter((d) => d.fecha !== fecha);
		} else {
			const resto = calendario.filter((d) => d.fecha !== fecha);
			calendario = [
				...resto,
				{ fecha, cerrado, nota: notaVal, mesas_deshabilitadas: meshDesh }
			].sort((a, b) => a.fecha.localeCompare(b.fecha));
		}
		diaEnEdicion = null;
		selectedCalDate = null;
	}

	function limpiarDia() {
		if (!diaEnEdicion) return;
		calendario = calendario.filter((d) => d.fecha !== diaEnEdicion!.fecha);
		diaEnEdicion = null;
		selectedCalDate = null;
	}

	function toggleMesaDeshab(mesaNumero: number) {
		if (!diaEnEdicion) return;
		const idx = diaEnEdicion.mesas_deshabilitadas.findIndex((d) => d.mesa_numero === mesaNumero);
		if (idx >= 0) {
			diaEnEdicion.mesas_deshabilitadas = diaEnEdicion.mesas_deshabilitadas.filter(
				(_, i) => i !== idx
			);
		} else {
			diaEnEdicion.mesas_deshabilitadas = [
				...diaEnEdicion.mesas_deshabilitadas,
				{ mesa_numero: mesaNumero, turnos: [] }
			];
		}
	}

	function cerrarEditorDia() {
		diaEnEdicion = null;
		selectedCalDate = null;
	}

	function onCalendarBackdropClick(event: MouseEvent) {
		if (event.target === event.currentTarget) {
			cerrarEditorDia();
		}
	}

	function irMesAnterior() {
		if (calMonth === 0) {
			calMonth = 11;
			calYear -= 1;
		} else {
			calMonth -= 1;
		}
	}

	function irMesSiguiente() {
		if (calMonth === 11) {
			calMonth = 0;
			calYear += 1;
		} else {
			calMonth += 1;
		}
	}

	function irAHoy() {
		calYear = hoy.getFullYear();
		calMonth = hoy.getMonth();
		selectCalDay(isoDate(hoy));
	}

	function toggleTurnoDeshab(mesaNumero: number, turno: TurnoApi) {
		if (!diaEnEdicion) return;
		diaEnEdicion.mesas_deshabilitadas = diaEnEdicion.mesas_deshabilitadas.map((d) => {
			if (d.mesa_numero !== mesaNumero) return d;
			const hasTurno = d.turnos.includes(turno);
			return { ...d, turnos: hasTurno ? d.turnos.filter((t) => t !== turno) : [...d.turnos, turno] };
		});
	}

	// ── Navigation ───────────────────────────────────────────────────────────────
	const pasoIndex = $derived(pasos.findIndex((item) => item.id === paso));

	function irA(p: Paso) {
		paso = p;
		error = '';
		mensaje = '';
	}

	function anterior() {
		if (pasoIndex > 0) irA(pasos[pasoIndex - 1].id);
	}

	// ── Submit handlers ──────────────────────────────────────────────────────────
	async function guardarRestaurant() {
		loading = true;
		error = '';
		try {
			const updated = await updateRestaurant(fetch, {
				nombre: restaurantForm.nombre,
				direccion: restaurantForm.direccion,
				acepta_reservas_externas: restaurantForm.acepta_reservas_externas
			});
			restaurantForm = {
				nombre: updated.nombre,
				direccion: updated.direccion ?? '',
				acepta_reservas_externas: updated.acepta_reservas_externas ?? true
			};
			irA('turnos');
		} catch (e) {
			error = e instanceof ApiError ? e.message : 'No se pudo guardar el restaurante';
		} finally {
			loading = false;
		}
	}

	async function guardarTurnos() {
		const solapado = turnosSuperpuestos();
		if (solapado) {
			error = solapado;
			return;
		}
		if (!turnos.some((t) => t.activo)) {
			error = 'Activa al menos un turno.';
			return;
		}
		loading = true;
		error = '';
		try {
			turnos = await saveTurnos(fetch, turnos);
			irA('mesas');
		} catch (e) {
			error = e instanceof ApiError ? e.message : 'No se pudieron guardar los turnos';
		} finally {
			loading = false;
		}
	}

	function agregarMesa() {
		const numero = nextMesaNumero(mesas);
		const index = mesas.length;
		mesas = [
			...mesas,
			{
				numero,
				capacidad: 2,
				pos_x: 80 + (index % 5) * 120,
				pos_y: 70 + Math.floor(index / 5) * 90,
				turnos_config: null,
				etiquetas: []
			}
		];
		selectedMesa = numero;
	}

	function eliminarMesa() {
		if (selectedMesa === null) return;
		mesas = mesas.filter((m) => m.numero !== selectedMesa);
		selectedMesa = mesas[0]?.numero ?? null;
	}

	function actualizarCapacidad(event: Event) {
		if (selectedMesa === null) return;
		const value = Number((event.target as HTMLInputElement).value);
		mesas = mesas.map((m) => (m.numero === selectedMesa ? { ...m, capacidad: value } : m));
	}

	function setAllTurnos(todos: boolean) {
		if (selectedMesa === null) return;
		mesas = mesas.map((m) =>
			m.numero === selectedMesa
				? {
						...m,
						turnos_config: todos
							? null
							: activeTurnos.length > 0
								? [activeTurnos[0]]
								: null
					}
				: m
		);
	}

	function toggleTurnoMesa(turno: TurnoApi) {
		if (selectedMesa === null || !mesaSeleccionada) return;
		const current = mesaSeleccionada.turnos_config ?? [...activeTurnos];
		const has = current.includes(turno);
		if (has && current.length === 1) return;
		const next = has ? current.filter((t) => t !== turno) : [...current, turno];
		const allChecked = activeTurnos.length > 0 && activeTurnos.every((t) => next.includes(t));
		mesas = mesas.map((m) =>
			m.numero === selectedMesa ? { ...m, turnos_config: allChecked ? null : next } : m
		);
	}

	function agregarEtiqueta() {
		const val = nuevaEtiqueta.trim();
		if (!val || !mesaSeleccionada) return;
		if ((mesaSeleccionada.etiquetas ?? []).includes(val)) {
			nuevaEtiqueta = '';
			return;
		}
		mesas = mesas.map((m) =>
			m.numero === selectedMesa ? { ...m, etiquetas: [...(m.etiquetas ?? []), val] } : m
		);
		nuevaEtiqueta = '';
	}

	function quitarEtiqueta(etiqueta: string) {
		if (!mesaSeleccionada) return;
		mesas = mesas.map((m) =>
			m.numero === selectedMesa
				? { ...m, etiquetas: (m.etiquetas ?? []).filter((e) => e !== etiqueta) }
				: m
		);
	}

	async function guardarMesas() {
		if (mesas.length === 0) {
			error = 'Añade al menos una mesa.';
			return;
		}
		loading = true;
		error = '';
		try {
			mesas = await saveMesas(fetch, mesas);
			irA('calendario');
		} catch (e) {
			error = e instanceof ApiError ? e.message : 'No se pudieron guardar las mesas';
		} finally {
			loading = false;
		}
	}

	async function guardarCalendario() {
		loading = true;
		error = '';
		try {
			calendario = await saveCalendario(fetch, calendario);
			irA('completar');
		} catch (e) {
			error = e instanceof ApiError ? e.message : 'No se pudo guardar el calendario';
		} finally {
			loading = false;
		}
	}

	async function onCompletar() {
		loading = true;
		error = '';
		mensaje = '';
		try {
			await completarOnboarding(fetch);
			mensaje = 'Onboarding completado. El restaurante ya acepta reservas públicas.';
			await invalidateAll();
		} catch (e) {
			error = e instanceof ApiError ? e.message : 'No se pudo completar el onboarding';
		} finally {
			loading = false;
		}
	}
</script>

<section class="onboarding-hero card">
	<div class="hero-copy">
		<p class="eyebrow">Onboarding administrativo</p>
		<h1>Configura una experiencia de reservas más clara y profesional</h1>
		<p class="hero-text">
			Ordena horarios, define el layout de mesas y gestiona excepciones del calendario en un flujo
			pensado para operar rápido.
		</p>
	</div>
	<div class="hero-panel">
		<div class="hero-stat">
			<span>Paso actual</span>
			<strong>{pasoIndex + 1}/{pasos.length}</strong>
		</div>
		<div class="hero-stat">
			<span>Mesas</span>
			<strong>{mesas.length}</strong>
		</div>
		<div class="hero-stat">
			<span>Turnos activos</span>
			<strong>{activeTurnos.length}</strong>
		</div>
		<div class="hero-stat">
			<span>Calendario</span>
			<strong>{calendarStats.total}</strong>
		</div>
	</div>
</section>

<ol class="steps steps-shell">
	{#each pasos as item, index (item.id)}
		<li class:active={paso === item.id} class:done={index < pasoIndex}>
			<button type="button" class="step-button" onclick={() => irA(item.id)}>
				<span class="step-index">{index + 1}</span>
				<span>{item.label}</span>
			</button>
		</li>
	{/each}
</ol>

{#if paso === 'restaurant'}
	<section class="card onboarding-card">
		<div class="section-heading">
			<div>
				<p class="eyebrow">Paso 1</p>
				<h2>Datos base del restaurante</h2>
				<p class="muted">Deja alineados los datos principales antes de abrir turnos y disponibilidad.</p>
			</div>
			<p class="section-note">Los cambios se guardan de inmediato al continuar.</p>
		</div>

		<form
			class="form"
			onsubmit={(event) => {
				event.preventDefault();
				guardarRestaurant();
			}}
		>
			<div class="form-grid form-grid-balanced">
				<label class="field">
					<span class="field-label">Nombre del restaurante</span>
					<input bind:value={restaurantForm.nombre} required placeholder="Ej. La Terraza" />
				</label>
				<label class="field">
					<span class="field-label">Dirección</span>
					<input bind:value={restaurantForm.direccion} placeholder="Calle, número, zona…" />
				</label>
			</div>

			<div class="preference-card">
				<div>
					<p class="field-label">Reservas externas</p>
					<p class="muted preference-copy">
						Mantén activo el canal público si quieres recibir reservas desde la vista `/reservar`.
					</p>
				</div>
				<label class="switch-row">
					<input
						type="checkbox"
						checked={restaurantForm.acepta_reservas_externas}
						onchange={(e) => toggleAceptaReservas((e.target as HTMLInputElement).checked)}
					/>
					<span>{restaurantForm.acepta_reservas_externas ? 'Activo' : 'Inactivo'}</span>
				</label>
			</div>

			{#if pendingAceptaReservas === false}
				<div class="confirm-banner" role="alert">
					<p>¿Desactivar reservas externas? La página pública dejará de aceptar nuevas reservas.</p>
					<div class="actions-row">
						<button type="button" class="danger" onclick={confirmarAceptaReservas}>Desactivar</button>
						<button type="button" class="secondary" onclick={() => (pendingAceptaReservas = null)}>
							Cancelar
						</button>
					</div>
				</div>
			{/if}

			{#if error}<p class="error">{error}</p>{/if}
			<div class="actions-row section-actions">
				<button type="submit" disabled={loading}>{loading ? 'Guardando…' : 'Guardar y continuar'}</button>
			</div>
		</form>
	</section>
{:else if paso === 'turnos'}
	<section class="card onboarding-card">
		<div class="section-heading">
			<div>
				<p class="eyebrow">Paso 2</p>
				<h2>Turnos en orden operativo</h2>
				<p class="muted">Configura el flujo lógico del día: mañana, tarde y noche.</p>
			</div>
			<p class="section-note">Activa solo los bloques que usarás realmente.</p>
		</div>

		<div class="turno-list modern-turnos">
			{#each orderedTurnos as turno, index (turno.turno)}
				<article class:inactive={!turno.activo} class="turno-card">
					<div class="turno-card-header">
						<div class="turno-identity">
							<span class="turno-order">0{index + 1}</span>
							<div>
								<h3>{turnoLabels[turno.turno]}</h3>
								<p class="muted">{turnoHints[turno.turno]}</p>
							</div>
						</div>
						<label class="switch-row switch-card">
							<input
								type="checkbox"
								checked={turno.activo}
								onchange={(event) =>
									updateTurnoConfig(turno.turno, {
										activo: (event.currentTarget as HTMLInputElement).checked
									})}
							/>
							<span>{turno.activo ? 'Activo' : 'Inactivo'}</span>
						</label>
					</div>

					<div class="turno-times-grid">
						<label class="field compact-field">
							<span class="field-label">Inicio</span>
							<input
								type="time"
								value={turno.hora_inicio ?? ''}
								disabled={!turno.activo}
								oninput={(event) =>
									updateTurnoConfig(turno.turno, {
										hora_inicio: (event.currentTarget as HTMLInputElement).value || null
									})}
							/>
						</label>
						<label class="field compact-field">
							<span class="field-label">Fin</span>
							<input
								type="time"
								value={turno.hora_fin ?? ''}
								disabled={!turno.activo}
								oninput={(event) =>
									updateTurnoConfig(turno.turno, {
										hora_fin: (event.currentTarget as HTMLInputElement).value || null
									})}
							/>
						</label>
					</div>
				</article>
			{/each}
		</div>

		{#if error}<p class="error">{error}</p>{/if}
		<div class="actions-row section-actions">
			<button type="button" class="secondary" onclick={anterior}>Atrás</button>
			<button type="button" disabled={loading} onclick={guardarTurnos}>
				{loading ? 'Guardando…' : 'Guardar y continuar'}
			</button>
		</div>
	</section>
{:else if paso === 'mesas'}
	<section class="card onboarding-card">
		<div class="section-heading">
			<div>
				<p class="eyebrow">Paso 3</p>
				<h2>Layout y perfiles de mesa</h2>
				<p class="muted">Organiza el plano y ajusta cada mesa sin perder contexto visual.</p>
			</div>
			<p class="section-note">Selecciona una mesa del plano para editarla.</p>
		</div>

		<div class="mesa-shell">
			<div class="panel-card mesa-stage-panel">
				<div class="panel-heading">
					<div>
						<h3>Plano interactivo</h3>
						<p class="muted">Arrastra, selecciona y reorganiza el salón en tiempo real.</p>
					</div>
					<span class="pill-info">{mesas.length} mesa{mesas.length === 1 ? '' : 's'}</span>
				</div>
				<MesaCanvas bind:mesas bind:selectedNumero={selectedMesa} />
				<div class="actions-row panel-actions">
					<button type="button" class="secondary" onclick={agregarMesa}>Añadir mesa</button>
					<button type="button" class="danger" disabled={selectedMesa === null} onclick={eliminarMesa}>
						Eliminar seleccionada
					</button>
				</div>
			</div>

			<aside class="panel-card mesa-config-panel">
				{#if mesaSeleccionada}
					{@const sugs = todasLasEtiquetas.filter(
						(e) => !(mesaSeleccionada.etiquetas ?? []).includes(e)
					)}
					<div class="panel-heading">
						<div>
							<h3>Mesa {mesaSeleccionada.numero}</h3>
							<p class="muted">Ajusta capacidad, turnos disponibles y etiquetas rápidas.</p>
						</div>
						<span class="pill-info">Seleccionada</span>
					</div>

					<label class="field compact-field field-compact-width">
						<span class="field-label">Capacidad</span>
						<input type="number" min="1" value={mesaSeleccionada.capacidad} oninput={actualizarCapacidad} />
					</label>

					{#if activeTurnos.length > 0}
						<div class="selection-panel">
							<div class="selection-heading">
								<h4>Disponibilidad por turno</h4>
								<p class="muted">
									Selecciona una o varias franjas. Si mantienes todos activos, se considera sin restricción.
								</p>
							</div>
							<div class="pill-group">
								<button
									type="button"
									class:active-pill={mesaSeleccionada.turnos_config === null}
									class="pill-button"
									onclick={() => setAllTurnos(true)}
								>
									Todos
								</button>
								{#each activeTurnos as t (t)}
									<button
										type="button"
										class:active-pill={
											mesaSeleccionada.turnos_config === null || mesaSeleccionada.turnos_config.includes(t)
										}
										class="pill-button"
										onclick={() => toggleTurnoMesa(t)}
									>
										{turnoLabels[t]}
									</button>
								{/each}
							</div>
						</div>
					{/if}

					<div class="selection-panel etiquetas-panel">
						<div class="selection-heading">
							<h4>Etiquetas</h4>
							<p class="muted">Usa etiquetas para identificar zonas VIP, terraza o combinaciones especiales.</p>
						</div>
						<div class="chip-list">
							{#each mesaSeleccionada.etiquetas ?? [] as e (e)}
								<span class="chip">
									{e}
									<button type="button" class="chip-remove" onclick={() => quitarEtiqueta(e)}>×</button>
								</span>
							{/each}
						</div>
						<div class="etiqueta-input-row">
							<input
								bind:value={nuevaEtiqueta}
								placeholder="Nueva etiqueta"
								onkeydown={(ev) => {
									if (ev.key === 'Enter') {
										ev.preventDefault();
										agregarEtiqueta();
									}
								}}
							/>
							<button type="button" class="secondary" onclick={agregarEtiqueta}>Añadir</button>
						</div>
						{#if sugs.length > 0}
							<div class="etiqueta-sugs">
								<span class="muted">Sugerencias</span>
								{#each sugs as sug (sug)}
									<button
										type="button"
										class="chip chip-sug"
										onclick={() => {
											mesas = mesas.map((m) =>
												m.numero === selectedMesa
													? { ...m, etiquetas: [...(m.etiquetas ?? []), sug] }
													: m
											);
										}}
									>
										{sug}
									</button>
								{/each}
							</div>
						{/if}
					</div>
				{:else}
					<div class="empty-panel">
						<h3>Selecciona una mesa</h3>
						<p class="muted">Haz clic sobre el plano para editar capacidad, turnos y etiquetas.</p>
					</div>
				{/if}
			</aside>
		</div>

		{#if error}<p class="error">{error}</p>{/if}
		<div class="actions-row section-actions">
			<button type="button" class="secondary" onclick={anterior}>Atrás</button>
			<button type="button" disabled={loading} onclick={guardarMesas}>
				{loading ? 'Guardando…' : 'Guardar y continuar'}
			</button>
		</div>
	</section>
{:else if paso === 'calendario'}
	<section class="card onboarding-card">
		<div class="section-heading">
			<div>
				<p class="eyebrow">Paso 4</p>
				<h2>Calendario operativo</h2>
				<p class="muted">Gestiona cierres, notas y mesas restringidas desde un editor más claro.</p>
			</div>
			<p class="section-note">Haz clic en cualquier día para abrir el editor contextual.</p>
		</div>

		<div class="calendar-summary-grid">
			<div class="summary-tile">
				<span>Total de excepciones</span>
				<strong>{calendarStats.total}</strong>
			</div>
			<div class="summary-tile">
				<span>Días cerrados</span>
				<strong>{calendarStats.cerrados}</strong>
			</div>
			<div class="summary-tile">
				<span>Con nota</span>
				<strong>{calendarStats.conNota}</strong>
			</div>
			<div class="summary-tile">
				<span>Con mesas limitadas</span>
				<strong>{calendarStats.conMesas}</strong>
			</div>
		</div>

		<div class="calendar-shell">
			<div class="calendar-toolbar">
				<div class="calendar-toolbar-group">
					<button type="button" class="secondary cal-arrow" onclick={irMesAnterior}>‹</button>
					<button
						type="button"
						class="cal-month-btn"
						onclick={() => {
							showMonthPicker = !showMonthPicker;
							monthPickerYear = calYear;
						}}
					>
						{formatMesAnio(calYear, calMonth)}
					</button>
					<button type="button" class="secondary cal-arrow" onclick={irMesSiguiente}>›</button>
				</div>
				<button type="button" class="secondary" onclick={irAHoy}>Hoy</button>
			</div>

			{#if showMonthPicker}
				<div class="month-picker">
					<div class="month-picker-nav">
						<button type="button" class="secondary" onclick={() => (monthPickerYear -= 1)}>‹</button>
						<span>{monthPickerYear}</span>
						<button type="button" class="secondary" onclick={() => (monthPickerYear += 1)}>›</button>
					</div>
					<div class="month-picker-grid">
						{#each MONTHS as m, mi (m)}
							<button
								type="button"
								class="month-cell"
								class:active={monthPickerYear === calYear && mi === calMonth}
								onclick={() => {
									calYear = monthPickerYear;
									calMonth = mi;
									showMonthPicker = false;
								}}
							>
								{m}
							</button>
						{/each}
					</div>
				</div>
			{/if}

			<div class="cal-grid">
				{#each DIAS_SEMANA as d (d)}
					<div class="cal-header-cell">{d}</div>
				{/each}
				{#each calGrid as cell, index (index)}
					{#if cell === null}
						<div class="cal-empty"></div>
					{:else}
						{@const fecha = isoDate(cell)}
						{@const diaData = calMap.get(fecha)}
						<button
							type="button"
							class="cal-day"
							class:cerrado={diaData?.cerrado}
							class:has-nota={!diaData?.cerrado && diaData?.nota}
							class:has-desh={diaData?.mesas_deshabilitadas && diaData.mesas_deshabilitadas.length > 0}
							class:selected={selectedCalDate === fecha}
							onclick={() => selectCalDay(fecha)}
						>
							<span class="cal-day-number">{cell.getDate()}</span>
							<span class="cal-day-state">
								{#if diaData?.cerrado}
									Cerrado
								{:else if diaData?.nota}
									Nota
								{:else if diaData?.mesas_deshabilitadas && diaData.mesas_deshabilitadas.length > 0}
									Mesas
								{:else}
									Libre
								{/if}
							</span>
						</button>
					{/if}
				{/each}
			</div>

			<div class="cal-legend">
				<span class="legend-item cerrado">Cerrado</span>
				<span class="legend-item has-nota">Con nota</span>
				<span class="legend-item has-desh">Mesa deshabilitada</span>
			</div>
		</div>

		{#if error}<p class="error">{error}</p>{/if}
		<div class="actions-row section-actions">
			<button type="button" class="secondary" onclick={anterior}>Atrás</button>
			<button type="button" disabled={loading} onclick={guardarCalendario}>
				{loading ? 'Guardando…' : 'Guardar y continuar'}
			</button>
		</div>
	</section>
{:else}
	<section class="card onboarding-card">
		<div class="section-heading">
			<div>
				<p class="eyebrow">Paso 5</p>
				<h2>Resumen final</h2>
				<p class="muted">Revisa la configuración y publica el flujo cuando todo esté listo.</p>
			</div>
			<p class="section-note">Puedes volver atrás y editar cualquier bloque antes de finalizar.</p>
		</div>

		<div class="summary-grid">
			<div class="summary-card">
				<span>Restaurante</span>
				<strong>{restaurantForm.nombre}</strong>
				<p>{restaurantForm.direccion || 'Sin dirección definida'}</p>
			</div>
			<div class="summary-card">
				<span>Reservas externas</span>
				<strong>{restaurantForm.acepta_reservas_externas ? 'Activadas' : 'Desactivadas'}</strong>
				<p>Controla la apertura del canal público.</p>
			</div>
			<div class="summary-card">
				<span>Turnos activos</span>
				<strong>{activeTurnos.length}</strong>
				<p>{activeTurnos.map((turno) => turnoLabels[turno]).join(' · ') || 'Sin turnos activos'}</p>
			</div>
			<div class="summary-card">
				<span>Mesas</span>
				<strong>{mesas.length}</strong>
				<p>Layout listo para operar.</p>
			</div>
			<div class="summary-card">
				<span>Excepciones de calendario</span>
				<strong>{calendario.length}</strong>
				<p>Días especiales, cierres y restricciones.</p>
			</div>
			<div class="summary-card">
				<span>Estado</span>
				<strong>{data.estado.completado ? 'Completado' : 'Pendiente de finalizar'}</strong>
				<p>{data.estado.completado ? 'El flujo ya está publicado.' : 'Aún falta confirmar la publicación.'}</p>
			</div>
		</div>

		{#if data.estado.completado}
			<p class="status-ok">El onboarding ya está completado. Puedes ajustar cualquier paso o volver al panel.</p>
		{:else}
			<p class="muted">Al completar, el restaurante empezará a aceptar reservas en `/reservar`.</p>
		{/if}

		{#if mensaje}<p class="status-ok">{mensaje}</p>{/if}
		{#if error}<p class="error">{error}</p>{/if}

		<div class="actions-row section-actions">
			<button type="button" class="secondary" onclick={anterior}>Atrás</button>
			{#if !data.estado.completado}
				<button type="button" disabled={loading} onclick={onCompletar}>
					{loading ? 'Completando…' : 'Completar onboarding'}
				</button>
			{/if}
			<a class="button-link secondary" href="/admin">Ir al panel</a>
		</div>
	</section>
{/if}

{#if diaEnEdicion}
	<div class="calendar-modal-backdrop" role="presentation" onclick={onCalendarBackdropClick}>
		<div class="calendar-modal card" role="dialog" aria-modal="true" aria-labelledby="calendar-editor-title">
			<div class="calendar-modal-header">
				<div>
					<p class="eyebrow">Editor de día</p>
					<h3 id="calendar-editor-title">{formatFecha(diaEnEdicion.fecha)}</h3>
					<p class="muted">Define cierres, notas internas y mesas fuera de servicio.</p>
				</div>
				<button type="button" class="secondary" onclick={cerrarEditorDia}>Cerrar</button>
			</div>

			<div class="calendar-modal-body">
				<div class="preference-card compact-preference">
					<div>
						<p class="field-label">Día cerrado</p>
						<p class="muted preference-copy">Marca el día como no disponible para todas las reservas.</p>
					</div>
					<label class="switch-row">
						<input type="checkbox" bind:checked={diaEnEdicion.cerrado} />
						<span>{diaEnEdicion.cerrado ? 'Cerrado' : 'Abierto'}</span>
					</label>
				</div>

				<label class="field">
					<span class="field-label">Nota del día</span>
					<input bind:value={diaEnEdicion.nota} placeholder="Ej. evento privado o mantenimiento" />
				</label>

				{#if mesas.length > 0}
					<div class="selection-panel modal-selection-panel">
						<div class="selection-heading">
							<h4>Mesas deshabilitadas</h4>
							<p class="muted">Activa solo las mesas afectadas. Si no marcas turnos, se bloquea todo el día.</p>
						</div>
						<div class="mesa-disable-grid">
							{#each mesas as mesa (mesa.numero)}
								{@const mesaDesh = diaEnEdicion.mesas_deshabilitadas.find(
									(d) => d.mesa_numero === mesa.numero
								)}
								<article class:active-disabled={mesaDesh !== undefined} class="disable-card">
									<div class="disable-card-header">
										<label class="inline-check">
											<input
												type="checkbox"
												checked={mesaDesh !== undefined}
												onchange={() => toggleMesaDeshab(mesa.numero)}
											/>
											<span>
												<strong>Mesa {mesa.numero}</strong>
												<small>{mesa.capacidad} personas</small>
											</span>
										</label>
									</div>
									{#if mesaDesh !== undefined && activeTurnos.length > 0}
										<div class="pill-group mini-pills">
											{#each activeTurnos as t (t)}
												<button
													type="button"
													class:active-pill={mesaDesh.turnos.includes(t)}
													class="pill-button"
													onclick={() => toggleTurnoDeshab(mesa.numero, t)}
												>
													{turnoLabels[t]}
												</button>
											{/each}
										</div>
									{/if}
								</article>
							{/each}
						</div>
					</div>
				{/if}
			</div>

			<div class="actions-row modal-actions">
				<button type="button" onclick={guardarDia}>Guardar día</button>
				<button type="button" class="danger" onclick={limpiarDia}>Limpiar</button>
				<button type="button" class="secondary" onclick={cerrarEditorDia}>Cancelar</button>
			</div>
		</div>
	</div>
{/if}

<style>
	:global(.admin-main) {
		padding-top: 2.5rem;
	}

	.onboarding-hero {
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
		font-size: 1rem;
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

	.hero-panel {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 0.85rem;
	}

	.hero-stat,
	.summary-tile,
	.summary-card,
	.panel-card,
	.turno-card,
	.preference-card,
	.selection-panel,
	.disable-card {
		background: color-mix(in srgb, var(--surface-solid) 78%, transparent);
		border: 1px solid var(--border);
		box-shadow: var(--shadow-soft);
	}

	.hero-stat {
		border-radius: 18px;
		padding: 1rem;
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
	}

	.hero-stat span,
	.summary-tile span,
	.summary-card span {
		font-size: 0.82rem;
		color: var(--text-muted);
	}

	.hero-stat strong,
	.summary-tile strong,
	.summary-card strong {
		font-size: 1.45rem;
		line-height: 1;
	}

	.steps-shell {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
		gap: 0.65rem;
		margin: 0 0 1.5rem;
		padding: 0;
		list-style: none;
	}

	.step-button {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: flex-start;
		gap: 0.7rem;
		padding: 0.9rem 1rem;
		border-radius: 18px;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface-solid) 84%, transparent);
		color: var(--text);
		box-shadow: none;
	}

	.step-index {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 1.9rem;
		height: 1.9rem;
		border-radius: 999px;
		background: var(--primary-soft);
		color: var(--primary);
		font-size: 0.85rem;
		font-weight: 700;
	}

	.steps li.active .step-button {
		background: linear-gradient(145deg, color-mix(in srgb, var(--primary) 22%, var(--surface-solid)), var(--surface-solid));
		border-color: color-mix(in srgb, var(--primary) 45%, var(--border));
	}

	.steps li.done .step-button {
		border-color: color-mix(in srgb, var(--primary) 30%, var(--border));
	}

	.onboarding-card {
		padding: 1.75rem;
	}

	.section-heading {
		display: flex;
		justify-content: space-between;
		gap: 1rem;
		align-items: flex-start;
		margin-bottom: 1.4rem;
	}

	.section-heading h2,
	.panel-heading h3,
	.turno-card h3,
	.calendar-modal-header h3 {
		margin: 0;
	}

	.section-note {
		margin: 0;
		max-width: 22rem;
		font-size: 0.9rem;
		color: var(--text-muted);
	}

	.form-grid-balanced {
		grid-template-columns: repeat(2, minmax(0, 1fr));
	}

	.field {
		gap: 0.5rem;
	}

	.field-label {
		font-size: 0.82rem;
		font-weight: 700;
		letter-spacing: 0.01em;
	}

	.preference-card {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 1rem 1.1rem;
		border-radius: 18px;
	}

	.preference-copy {
		margin: 0.2rem 0 0;
		max-width: 44ch;
	}

	.switch-row {
		display: inline-flex;
		align-items: center;
		gap: 0.65rem;
		font-weight: 700;
		white-space: nowrap;
	}

	.switch-card {
		padding-left: 1rem;
	}

	.confirm-banner {
		padding: 1rem 1.1rem;
		border: 1px solid color-mix(in srgb, var(--danger) 35%, var(--border));
		background: color-mix(in srgb, var(--danger-soft) 80%, var(--surface-solid));
		border-radius: 18px;
	}

	.confirm-banner p {
		margin: 0 0 0.75rem;
	}

	.section-actions {
		margin-top: 1.25rem;
	}

	.modern-turnos {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 1rem;
	}

	.turno-card {
		border-radius: 20px;
		padding: 1rem;
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}

	.turno-card.inactive {
		opacity: 0.72;
	}

	.turno-card-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 0.75rem;
	}

	.turno-identity {
		display: flex;
		gap: 0.8rem;
	}

	.turno-order {
		flex: 0 0 auto;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 2.1rem;
		height: 2.1rem;
		border-radius: 14px;
		background: var(--primary-soft);
		color: var(--primary);
		font-weight: 800;
	}

	.turno-times-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 0.75rem;
	}

	.compact-field input {
		min-height: 2.9rem;
	}

	.mesa-shell {
		display: grid;
		grid-template-columns: minmax(0, 1.55fr) minmax(20rem, 1fr);
		gap: 1rem;
	}

	.panel-card {
		border-radius: 20px;
		padding: 1rem;
	}

	.panel-heading {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 0.9rem;
	}

	.pill-info {
		display: inline-flex;
		align-items: center;
		padding: 0.45rem 0.7rem;
		border-radius: 999px;
		font-size: 0.78rem;
		font-weight: 700;
		background: var(--primary-soft);
		color: var(--primary);
	}

	.mesa-stage-panel :global(.canvas-wrap) {
		gap: 0.85rem;
	}

	.mesa-config-panel {
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}

	.field-compact-width {
		max-width: 10rem;
	}

	.selection-panel {
		padding: 1rem;
		border-radius: 18px;
	}

	.selection-heading {
		margin-bottom: 0.8rem;
	}

	.selection-heading h4 {
		margin: 0 0 0.2rem;
	}

	.pill-group {
		display: flex;
		flex-wrap: wrap;
		gap: 0.55rem;
	}

	.pill-button {
		padding: 0.55rem 0.85rem;
		border-radius: 999px;
		border: 1px solid var(--border-strong);
		background: color-mix(in srgb, var(--surface-solid) 82%, transparent);
		color: var(--text);
		font-weight: 700;
		box-shadow: none;
	}

	.pill-button.active-pill {
		background: linear-gradient(180deg, var(--primary) 0%, var(--primary-hover) 100%);
		color: #fff;
		border-color: transparent;
		box-shadow: 0 12px 20px rgba(37, 99, 235, 0.18);
	}

	.etiquetas-panel {
		gap: 0.75rem;
	}

	.chip-list,
	.etiqueta-sugs {
		display: flex;
		flex-wrap: wrap;
		gap: 0.45rem;
		align-items: center;
	}

	.chip {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		padding: 0.35rem 0.7rem;
		border-radius: 999px;
		background: var(--primary-soft);
		border: 1px solid color-mix(in srgb, var(--primary) 28%, var(--border));
		color: var(--primary);
		font-size: 0.82rem;
		box-shadow: none;
	}

	.chip-remove {
		padding: 0;
		background: transparent;
		border: none;
		box-shadow: none;
		color: inherit;
		line-height: 1;
	}

	.chip-sug {
		cursor: pointer;
	}

	.etiqueta-input-row {
		display: grid;
		grid-template-columns: minmax(0, 1fr) auto;
		gap: 0.6rem;
	}

	.empty-panel {
		min-height: 100%;
		display: flex;
		flex-direction: column;
		justify-content: center;
		align-items: flex-start;
		gap: 0.5rem;
		padding: 1rem;
		border-radius: 18px;
		background: color-mix(in srgb, var(--surface-solid) 72%, transparent);
		border: 1px dashed var(--border-strong);
	}

	.calendar-summary-grid,
	.summary-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
		gap: 0.85rem;
	}

	.calendar-summary-grid {
		margin-bottom: 1rem;
	}

	.summary-tile,
	.summary-card {
		padding: 1rem;
		border-radius: 18px;
	}

	.summary-card p {
		margin: 0.4rem 0 0;
		color: var(--text-muted);
	}

	.calendar-shell {
		padding: 1rem;
		border-radius: 22px;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface-solid) 74%, transparent);
		box-shadow: var(--shadow-soft);
	}

	.calendar-toolbar,
	.calendar-toolbar-group {
		display: flex;
		align-items: center;
		gap: 0.7rem;
	}

	.calendar-toolbar {
		justify-content: space-between;
		margin-bottom: 0.8rem;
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

	.cal-grid {
		display: grid;
		grid-template-columns: repeat(7, minmax(0, 1fr));
		gap: 0.45rem;
	}

	.cal-header-cell {
		text-align: center;
		padding-bottom: 0.4rem;
		font-size: 0.8rem;
		font-weight: 700;
		color: var(--text-muted);
	}

	.cal-empty,
	.cal-day {
		min-height: 5.2rem;
	}

	.cal-day {
		display: flex;
		flex-direction: column;
		justify-content: space-between;
		align-items: flex-start;
		padding: 0.75rem;
		border-radius: 18px;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface-solid) 88%, transparent);
		box-shadow: none;
		color: var(--text);
		text-align: left;
	}

	.cal-day-number {
		font-size: 1rem;
		font-weight: 800;
	}

	.cal-day-state {
		font-size: 0.76rem;
		font-weight: 700;
		color: var(--text-muted);
	}

	.cal-day.selected {
		border-color: color-mix(in srgb, var(--primary) 55%, var(--border));
		box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 20%, transparent);
	}

	.cal-day.cerrado {
		background: color-mix(in srgb, var(--danger-soft) 72%, var(--surface-solid));
	}

	.cal-day.has-nota {
		background: color-mix(in srgb, #facc15 12%, var(--surface-solid));
	}

	.cal-day.has-desh {
		background: color-mix(in srgb, #fb923c 12%, var(--surface-solid));
	}

	.cal-legend {
		display: flex;
		flex-wrap: wrap;
		gap: 1rem;
		margin-top: 0.9rem;
		font-size: 0.82rem;
	}

	.legend-item {
		display: inline-flex;
		align-items: center;
		gap: 0.45rem;
		color: var(--text-muted);
	}

	.legend-item::before {
		content: '';
		display: inline-block;
		width: 0.9rem;
		height: 0.9rem;
		border-radius: 0.25rem;
		border: 1px solid var(--border-strong);
	}

	.legend-item.cerrado::before {
		background: color-mix(in srgb, var(--danger-soft) 72%, var(--surface-solid));
	}

	.legend-item.has-nota::before {
		background: color-mix(in srgb, #facc15 12%, var(--surface-solid));
	}

	.legend-item.has-desh::before {
		background: color-mix(in srgb, #fb923c 12%, var(--surface-solid));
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
		width: min(100%, 48rem);
		max-height: calc(100vh - 4rem);
		overflow: auto;
		padding: 1.35rem;
	}

	.calendar-modal-header {
		display: flex;
		justify-content: space-between;
		gap: 1rem;
		align-items: flex-start;
		margin-bottom: 1rem;
	}

	.calendar-modal-body {
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}

	.compact-preference {
		padding: 0.9rem 1rem;
	}

	.modal-selection-panel {
		padding: 1rem;
	}

	.mesa-disable-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
		gap: 0.75rem;
	}

	.disable-card {
		padding: 0.85rem;
		border-radius: 16px;
	}

	.disable-card.active-disabled {
		border-color: color-mix(in srgb, var(--primary) 45%, var(--border));
		box-shadow: 0 0 0 1px color-mix(in srgb, var(--primary) 18%, transparent);
	}

	.disable-card-header small {
		display: block;
		margin-top: 0.1rem;
		color: var(--text-muted);
	}

	.mini-pills {
		margin-top: 0.75rem;
	}

	.modal-actions {
		margin-top: 1.1rem;
	}

	.inline-check {
		display: inline-flex;
		align-items: flex-start;
		gap: 0.6rem;
	}

	@media (max-width: 960px) {
		.onboarding-hero,
		.mesa-shell,
		.modern-turnos {
			grid-template-columns: 1fr;
		}

		.hero-panel {
			grid-template-columns: repeat(4, minmax(0, 1fr));
		}
	}

	@media (max-width: 720px) {
		.section-heading,
		.calendar-toolbar,
		.calendar-toolbar-group,
		.preference-card,
		.turno-card-header,
		.calendar-modal-header {
			flex-direction: column;
			align-items: stretch;
		}

		.form-grid-balanced,
		.turno-times-grid,
		.month-picker-grid,
		.hero-panel {
			grid-template-columns: 1fr 1fr;
		}

		.steps-shell {
			grid-template-columns: 1fr;
		}
	}

	@media (max-width: 560px) {
		.form-grid-balanced,
		.turno-times-grid,
		.month-picker-grid,
		.hero-panel,
		.calendar-summary-grid,
		.summary-grid {
			grid-template-columns: 1fr;
		}

		.etiqueta-input-row {
			grid-template-columns: 1fr;
		}

		.cal-grid {
			gap: 0.3rem;
		}

		.cal-day,
		.cal-empty {
			min-height: 4.6rem;
		}
	}
</style>
