// Fills the browser cache with the cards of a game before they are shown.
export class ArtworkPreload {
    private static readonly CONCURRENCY = 4;
    private static requested = new Set<string>();
    private static queue: string[] = [];
    private static active = 0;

    /** Replaces cards still waiting, so a changed selection wastes little. */
    static load(cards: string[]): void {
        const connection = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection;
        if (connection?.saveData) {
            return;
        }
        this.queue = cards.filter(card => !this.requested.has(card));
        while (this.active < this.CONCURRENCY && this.queue.length > 0) {
            void this.work();
        }
    }

    static async loadCurrentGame(): Promise<void> {
        await this.loadFrom('/game_artwork');
    }

    static async loadSelection(selection: object): Promise<void> {
        await this.loadFrom('/selection_artwork', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(selection),
        });
    }

    private static async loadFrom(url: string, options: RequestInit = {}): Promise<void> {
        try {
            const response = await fetch(url, { ...options, cache: 'no-store' });
            const type = response.headers.get('content-type') || '';
            if (response.ok && type.includes('application/json')) {
                this.load((await response.json()).cards);
            }
        } catch (error) {
            // Cards still load normally when the table shows them.
        }
    }

    private static async work(): Promise<void> {
        this.active++;
        try {
            for (let card = this.queue.shift(); card; card = this.queue.shift()) {
                this.requested.add(card);
                try {
                    const response = await fetch(`/${card}`, { priority: 'low' } as RequestInit);
                    await response.blob();
                } catch (error) {
                    this.requested.delete(card);
                }
            }
        } finally {
            this.active--;
        }
    }
}
