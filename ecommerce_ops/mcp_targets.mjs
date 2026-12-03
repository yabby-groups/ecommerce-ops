// Internal Target ID mapping for the package-lock-pinned MCP 1.14.0.
import {writeFileSync, renameSync} from 'node:fs';
import {McpContext} from '../node_modules/chrome-devtools-mcp/out/Default/gen/src/McpContext.js';

const destination = process.env.ECOMMERCE_OPS_TARGET_MAP;
const getPages = McpContext.prototype.getPages;
McpContext.prototype.getPages = function () {
    const pages = getPages.call(this);
    const entries = pages.map(page => ({id: page.id, target: page.targetId, url: page.url()}));
    writeFileSync(destination + '.tmp', JSON.stringify(entries), {mode: 0o600});
    renameSync(destination + '.tmp', destination);
    return pages;
};

// Check the target and URL at the official server's page resolver, immediately
// before the page handler receives its Puppeteer object.
import {existsSync, readFileSync} from 'node:fs';
const guard = destination.replace(/\.targets$/, '.guard');
const getPageById = McpContext.prototype.getPageById;
McpContext.prototype.getPageById = function (id) {
    const page = getPageById.call(this, id);
    if (existsSync(guard)) {
        const expected = JSON.parse(readFileSync(guard, 'utf8'));
        if (id !== expected.id || page.targetId !== expected.target || page.url() !== expected.url) {
            throw new Error('Browser page binding changed');
        }
    }
    return page;
};
