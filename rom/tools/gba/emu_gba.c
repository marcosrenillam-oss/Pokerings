/* Emulador de GBA con guion (mGBA). Lee órdenes de stdin, una por línea:
 *   w N                espera N fotogramas sin pulsar nada
 *   p TECLAS N         mantiene TECLAS (a,b,l,r,start,select,up,down,left,right; unidas con +) N fotogramas
 *                      y suelta durante 4
 *   s RUTA.ppm         captura de pantalla (240 x 160)
 *   guarda RUTA        guarda el estado; carga RUTA lo restaura
 *   lee DIR N          imprime N bytes de memoria desde DIR (hex)
 *   pon DIR HEX        escribe en memoria los bytes HEX (p. ej. 'pon 02037320 00ff0008')
 *   vuelca DIR N RUTA  guarda N bytes de memoria desde DIR en el fichero RUTA
 *   reinicia           reinicia la consola (la partida guardada se conserva)
 *   fin
 * Uso: emu_gba ROM [ESTADO_INICIAL] < guion */
#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba/gba/interface.h>
#include <mgba/internal/gba/input.h>
#include <mgba/core/log.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void nolog(struct mLogger *l, int c, enum mLogLevel lv, const char *f, va_list a) {
	(void) l; (void) c; (void) lv; (void) f; (void) a;
}
static struct mLogger silencio = {.log = nolog};

static struct mCore *core;
static color_t *buf;

static int teclas(char *s) {
	int k = 0;
	for (char *t = strtok(s, "+"); t; t = strtok(NULL, "+")) {
		if (!strcmp(t, "a")) k |= 1 << GBA_KEY_A;
		else if (!strcmp(t, "b")) k |= 1 << GBA_KEY_B;
		else if (!strcmp(t, "select")) k |= 1 << GBA_KEY_SELECT;
		else if (!strcmp(t, "start")) k |= 1 << GBA_KEY_START;
		else if (!strcmp(t, "right")) k |= 1 << GBA_KEY_RIGHT;
		else if (!strcmp(t, "left")) k |= 1 << GBA_KEY_LEFT;
		else if (!strcmp(t, "up")) k |= 1 << GBA_KEY_UP;
		else if (!strcmp(t, "down")) k |= 1 << GBA_KEY_DOWN;
		else if (!strcmp(t, "r")) k |= 1 << GBA_KEY_R;
		else if (!strcmp(t, "l")) k |= 1 << GBA_KEY_L;
	}
	return k;
}

static void correr(int keys, int n) {
	core->setKeys(core, keys);
	for (int i = 0; i < n; i++) core->runFrame(core);
}

static void captura(const char *ruta) {
	FILE *f = fopen(ruta, "wb");
	if (!f) { perror(ruta); return; }
	fprintf(f, "P6\n240 160\n255\n");
	for (int i = 0; i < 240 * 160; i++) {
		uint32_t c = buf[i];
		unsigned char px[3] = {c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF};
		fwrite(px, 1, 3, f);
	}
	fclose(f);
}

static void guardar(const char *ruta) {
	size_t n = core->stateSize(core);
	void *d = malloc(n);
	core->saveState(core, d);
	FILE *f = fopen(ruta, "wb");
	fwrite(d, 1, n, f);
	fclose(f);
	free(d);
}

static int cargar(const char *ruta) {
	FILE *f = fopen(ruta, "rb");
	if (!f) { perror(ruta); return 0; }
	size_t n = core->stateSize(core);
	void *d = malloc(n);
	size_t r = fread(d, 1, n, f);
	fclose(f);
	int ok = r == n && core->loadState(core, d);
	free(d);
	return ok;
}

int main(int argc, char **argv) {
	if (argc < 2) { fprintf(stderr, "uso: %s ROM [ESTADO]\n", argv[0]); return 1; }
	mLogSetDefaultLogger(&silencio);
	core = mCoreFind(argv[1]);
	if (!core || !core->init(core)) { fprintf(stderr, "no se pudo iniciar el núcleo\n"); return 1; }
	mCoreInitConfig(core, NULL);
	buf = calloc(256 * 256, sizeof(color_t));
	core->setVideoBuffer(core, buf, 240);
	if (!mCoreLoadFile(core, argv[1])) { fprintf(stderr, "no se pudo cargar la ROM\n"); return 1; }
	core->reset(core);
	if (argc > 2 && !cargar(argv[2])) { fprintf(stderr, "no se pudo cargar el estado\n"); return 1; }
	char linea[512];
	while (fgets(linea, sizeof linea, stdin)) {
		char orden[32] = {0}, a1[400] = {0}, a2[64] = {0};
		int n = sscanf(linea, "%31s %399s %63s", orden, a1, a2);
		if (n < 1 || orden[0] == '#') continue;
		if (!strcmp(orden, "w")) correr(0, atoi(a1));
		else if (!strcmp(orden, "p")) { correr(teclas(a1), atoi(a2)); correr(0, 4); }
		else if (!strcmp(orden, "s")) captura(a1);
		else if (!strcmp(orden, "guarda")) guardar(a1);
		else if (!strcmp(orden, "carga")) { if (!cargar(a1)) fprintf(stderr, "fallo al cargar %s\n", a1); }
		else if (!strcmp(orden, "lee")) {
			unsigned dir = strtoul(a1, NULL, 16);
			int k = atoi(a2);
			printf("mem %08x:", dir);
			for (int i = 0; i < k; i++) printf(" %02x", core->busRead8(core, dir + i));
			printf("\n");
			fflush(stdout);
		} else if (!strcmp(orden, "pon")) {
			unsigned dir = strtoul(a1, NULL, 16);
			for (int i = 0; a2[2 * i] && a2[2 * i + 1]; i++) {
				char h[3] = {a2[2 * i], a2[2 * i + 1], 0};
				core->busWrite8(core, dir + i, strtoul(h, NULL, 16));
			}
		} else if (!strcmp(orden, "vuelca")) {
			char a3[400] = {0};
			sscanf(linea, "%*s %*s %*s %399s", a3);
			unsigned dir = strtoul(a1, NULL, 16);
			int k = atoi(a2);
			FILE *f = fopen(a3, "wb");
			if (f) {
				for (int i = 0; i < k; i++) fputc(core->busRead8(core, dir + i), f);
				fclose(f);
			}
		} else if (!strcmp(orden, "reinicia")) core->reset(core);
		else if (!strcmp(orden, "fin")) break;
	}
	core->deinit(core);
	return 0;
}
