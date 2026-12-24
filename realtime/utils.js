const { get_conf } = require("../node_utils");
const conf = get_conf();

function get_hostname(url) {
	if (!url) return undefined;
	try {
		const { hostname, username, password } = new URL(url.indexOf("://") > -1 ? url : `http://${url}`);
		// nginx routes "site.com:1@other.com" to site.com, but a request to it goes to other.com
		return username || password || url.includes("@") ? undefined : hostname;
	} catch (e) {
		return undefined;
	}
}

function get_url(socket, path) {
	if (!path) {
		path = "";
	}
	let url = socket.request.headers.origin;
	if (conf.developer_mode) {
		let [protocol, host, port] = url.split(":");
		port = conf.webserver_port;
		url = `${protocol}:${host}:${port}`;
	}
	return url + path;
}

module.exports = {
	get_hostname,
	get_url,
};
