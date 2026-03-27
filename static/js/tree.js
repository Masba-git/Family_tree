// Family Tree Visualization
document.addEventListener('DOMContentLoaded', function() {
    const container = document.getElementById('mynetwork');
    
    if (!container) {
        console.error('Network container not found');
        return;
    }
    
    container.innerHTML = '<div class="loading text-center p-5">Loading family tree data...</div>';
    
    fetch('/api/tree')
        .then(response => response.json())
        .then(data => {
            if (!data.nodes || data.nodes.length === 0) {
                container.innerHTML = '<div class="alert alert-info text-center p-5">No family members found. <a href="/admin/login">Login as admin</a> to add members.</div>';
                return;
            }
            
            container.innerHTML = '';
            
            const nodes = new vis.DataSet(data.nodes);
            const edges = new vis.DataSet(data.edges);
            
            const options = {
                nodes: {
                    shape: 'dot',
                    size: 30,
                    font: { size: 14 },
                    borderWidth: 2
                },
                edges: {
                    arrows: { to: { enabled: true } },
                    smooth: true
                },
                physics: {
                    stabilization: { iterations: 100 }
                }
            };
            
            const network = new vis.Network(container, { nodes, edges }, options);
            
            network.on('click', function(params) {
                if (params.nodes.length > 0) {
                    window.location.href = '/member/' + params.nodes[0];
                }
            });
            
            network.fit();
        })
        .catch(error => {
            console.error('Error:', error);
            container.innerHTML = '<div class="alert alert-danger text-center p-5">Error loading family tree. Please refresh the page.</div>';
        });
});