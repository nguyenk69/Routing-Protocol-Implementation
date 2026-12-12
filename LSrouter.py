####################################################
# LSrouter.py
# Name: Trần Thảo Nguyên
# MSV: 24020595 
#####################################################

import json
import heapq
from router import Router
from packet import Packet

class LSrouter(Router):
    """Link state routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        # TODO
        self.forwarding_table = {}  # {dst_addr: out_port}
        self.neighbors = {}         # {port: (endpoint_addr, cost)}
        self.seq_num = 0            # Số thứ tự gói tin LSP của chính router này
        # lsdb lưu: {router_addr: (seq_num, {neighbor_addr: cost})}
        self.lsdb = {self.addr: (self.seq_num, {})}
    def _broadcast_own_lsp(self):
        """Gửi thông tin Link-State của chính router này cho tất cả hàng xóm."""
        seq, links = self.lsdb[self.addr]
        content = json.dumps({
            "origin": self.addr,
            "seq": seq,
            "links": links
        })
        for port, (neighbor_addr, _) in self.neighbors.items():
            pkt = Packet(Packet.ROUTING, self.addr, neighbor_addr, content)
            self.send(port, pkt)

    def _update_own_lsdb(self):
        """Cập nhật bản ghi của chính router này trong LSDB từ self.neighbors."""
        self.seq_num += 1
        links = {neighbor: cost for neighbor, cost in self.neighbors.values()}
        self.lsdb[self.addr] = (self.seq_num, links)

    def _recompute_routes(self):
        """Chạy thuật toán Dijkstra để tính lại self.forwarding_table."""
        # Xây dựng đồ thị kề từ self.lsdb
        graph = {}
        for u, (_, links) in self.lsdb.items():
            graph.setdefault(u, {})
            for v, cost in links.items():
                graph[u][v] = cost
                graph.setdefault(v, {})
                # Đảm bảo hai chiều nếu nút v chưa kịp gửi LSP hoặc đã gửi
                if u not in graph[v]:
                    graph[v][u] = cost

        # Thuật toán Dijkstra từ self.addr
        dist = {self.addr: 0}
        first_hop = {}  # Lưu địa chỉ hàng xóm bước nhảy đầu tiên để tới đích
        pq = [(0, self.addr)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, float("inf")):
                continue
            for v, cost in graph.get(u, {}).items():
                # Bỏ qua các cạnh một chiều đã bị xóa ở đầu bên kia
                if v in self.lsdb and u not in self.lsdb[v][1]:
                    continue
                new_dist = d + cost
                if new_dist < dist.get(v, float("inf")):
                    dist[v] = new_dist
                    # Nếu u là chính mình thì bước nhảy đầu tiên chính là v
                    first_hop[v] = v if u == self.addr else first_hop[u]
                    heapq.heappush(pq, (new_dist, v))

        # Ánh xạ từ first_hop sang cổng (port) tương ứng trong self.neighbors
        addr_to_port = {addr: port for port, (addr, _) in self.neighbors.items()}
        new_table = {}
        for dst, hop_addr in first_hop.items():
            if hop_addr in addr_to_port:
                new_table[dst] = addr_to_port[hop_addr]
        self.forwarding_table = new_table

    def handle_packet(self, port, packet):
        """Process incoming packet."""
        # TODO
        if packet.is_traceroute:
            if packet.dst_addr in self.forwarding_table:
                self.send(self.forwarding_table[packet.dst_addr], packet)
        else:
            data = json.loads(packet.content)
            origin = data["origin"]
            seq = data["seq"]
            links = data["links"]

            # Chỉ xử lý nếu chưa có thông tin về origin hoặc gói tin có seq mới hơn
            if origin not in self.lsdb or seq > self.lsdb[origin][0]:
                self.lsdb[origin] = (seq, links)
                self._recompute_routes()
                # Flooding: Chuyển tiếp gói tin cho tất cả hàng xóm TRỪ cổng vừa nhận
                for out_port, (neighbor_addr, _) in self.neighbors.items():
                    if out_port != port:
                        pkt = Packet(Packet.ROUTING, self.addr, neighbor_addr, packet.content)
                        self.send(out_port, pkt)

    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        # TODO
        self.neighbors[port] = (endpoint, cost)
        self._update_own_lsdb()
        self._recompute_routes()
        self._broadcast_own_lsp()

    def handle_remove_link(self, port):
        """Handle removed link."""
        # TODO
        if port in self.neighbors:
            del self.neighbors[port]
            self._update_own_lsdb()
            self._recompute_routes()
            self._broadcast_own_lsp()

    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            # TODO
            self._broadcast_own_lsp()

    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        # TODO
        return f"LSrouter(addr={self.addr}, table={self.forwarding_table})"
