export type Dir = 'n' | 's' | 'e' | 'o';

export const DIRS: Record<Dir, [number, number]> = { n: [0, -1], s: [0, 1], e: [1, 0], o: [-1, 0] };
export const DIR_ROW: Record<Dir, number> = { s: 0, o: 1, e: 2, n: 3 };
export const OPPOSITE: Record<Dir, Dir> = { n: 's', s: 'n', e: 'o', o: 'e' };

export interface SceneEvent {
  t: 'puerta' | 'salida' | 'cofre' | 'objeto' | 'cartel' | 'descanso';
  id: string;
  x: number;
  y: number;
  /** escena destino (puertas y salidas) */
  a?: string;
  /** portal de llegada en la escena destino */
  p?: string;
  /** dirección en la que aparece el jugador al llegar a este portal */
  llega?: Dir;
  nombre?: string;
  color?: string;
  /** objeto contenido (cofres y objetos sueltos) */
  item?: string;
  n?: number;
  texto?: string;
  /** se activa al pisar (salidas de borde) en vez de con la acción */
  pisar?: boolean;
  /** requisito (bandera) para usar la puerta */
  req?: string;
  reqTexto?: string;
}

export interface CreatureSpawn {
  tipo: string;
  zona: [number, number, number, number];
  n: number;
}

export interface SceneData {
  id: string;
  zona: string;
  tipo: 'exterior' | 'interior';
  nombre: string;
  w: number;
  h: number;
  bg: string;
  alto?: string;
  /** piezas de la capa frontal: [x, y, w, h, baseY] en píxeles */
  piezas: [number, number, number, number, number][];
  col: string;
  inicio: [number, number];
  eventos: SceneEvent[];
  fx: {
    agua?: [number, number][];
    antorchas?: [number, number][];
    humo?: [number, number][];
    lava?: [number, number][];
    rueda?: [number, number][];
    hojas?: boolean;
    ceniza?: boolean;
    nieve?: boolean;
  };
  bioma?: string;
  musica?: string;
  escala?: number;
  verificada?: boolean;
  fuente?: string;
  criaturas?: CreatureSpawn[];
  /** desplazamiento del fondo cuando la sala es menor que la cámara */
}

export interface SpriteMeta {
  celda: number;
  ancla: [number, number];
  reparto: Record<string, { id: string; nombre: string; alto: number }>;
}
